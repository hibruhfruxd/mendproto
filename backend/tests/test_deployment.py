"""Deployment-readiness tests: Azure Blob storage (mocked SDK), production
startup guards, and /health degraded-state behavior.

No network calls are made; azure.storage.blob is replaced with a fake
in-memory implementation. The real Mendaly DB is never touched — conftest
points DATABASE_URL at a throwaway sqlite file.
"""

import os

import pytest

from app.services import storage as storage_module


# ---------------------------------------------------------------- fake blob SDK
class FakeDownload:
    def __init__(self, data: bytes):
        self._data = data

    def readall(self) -> bytes:
        return self._data

    def chunks(self, chunk_size: int = 65536):
        for offset in range(0, len(self._data), chunk_size):
            yield self._data[offset:offset + chunk_size]


class FakeBlobClient:
    store = {}

    def __init__(self, name: str):
        self.name = name

    def upload_blob(self, data, overwrite: bool = False):
        FakeBlobClient.store[self.name] = bytes(data)

    def download_blob(self) -> FakeDownload:
        if self.name not in FakeBlobClient.store:
            from azure.core.exceptions import ResourceNotFoundError

            raise ResourceNotFoundError(f"BlobNotFound: {self.name}")
        return FakeDownload(FakeBlobClient.store[self.name])

    def exists(self, **kwargs) -> bool:
        return self.name in FakeBlobClient.store

    def delete_blob(self):
        from azure.core.exceptions import ResourceNotFoundError

        try:
            del FakeBlobClient.store[self.name]
        except KeyError:
            raise ResourceNotFoundError(f"BlobNotFound: {self.name}")


class FakeContainerClient:
    def __init__(self, container: str):
        self.container_name = container

    def get_blob_client(self, name: str) -> FakeBlobClient:
        return FakeBlobClient(f"{self.container_name}/{name}")

    def exists(self, **kwargs) -> bool:
        return True


class FakeBlobServiceClient:
    @classmethod
    def from_connection_string(cls, conn_str: str, **kwargs):
        FakeBlobServiceClient.last_conn_str = conn_str
        return cls()

    def get_container_client(self, container: str) -> FakeContainerClient:
        return FakeContainerClient(container)


@pytest.fixture()
def fake_azure(monkeypatch):
    FakeBlobClient.store = {}
    monkeypatch.setattr("azure.storage.blob.BlobServiceClient", FakeBlobServiceClient)
    monkeypatch.setattr("app.config.STORAGE_BACKEND", "azure")
    monkeypatch.setattr("app.config.AZURE_STORAGE_CONNECTION_STRING", "fake-connection-string")
    monkeypatch.setattr("app.config.AZURE_STORAGE_CONTAINER", "testcontainer")
    storage_module.reset_storage_for_tests()
    yield FakeBlobClient.store
    storage_module.reset_storage_for_tests()


def test_azure_save_read_exists_delete_roundtrip(fake_azure):
    storage = storage_module.get_storage()
    key = storage.save("uploads/upl_1_hello.txt", b"hello world")
    assert key == "uploads/upl_1_hello.txt"
    assert storage.exists(key)
    assert storage.read(key) == b"hello world"
    assert storage.read_text(key) == "hello world"
    assert storage.delete(key) is True
    assert not storage.exists(key)
    assert storage.delete(key) is False


def test_azure_missing_blob_raises_filenotfound(fake_azure):
    storage = storage_module.get_storage()
    with pytest.raises(FileNotFoundError):
        storage.read("uploads/nope.bin")
    assert storage.read_text("uploads/nope.bin") is None
    with pytest.raises(FileNotFoundError):
        next(iter(storage.iter_read("uploads/nope.bin")))


def test_azure_iter_read_streams_all_bytes(fake_azure):
    storage = storage_module.get_storage()
    payload = os.urandom(200_000)
    storage.save("audio/big.wav", payload)
    assert b"".join(storage.iter_read("audio/big.wav", chunk_size=4096)) == payload


def test_azure_ping_reports_ok_and_failure(fake_azure, monkeypatch):
    storage = storage_module.get_storage()
    assert storage.ping() == "ok"

    def boom(**kwargs):
        raise RuntimeError("network down")

    monkeypatch.setattr(FakeContainerClient, "exists", boom)
    assert storage.ping() == "degraded"


def test_azure_upload_route_stores_blob_and_keeps_ownership(client, fake_azure, user_and_persona, auth_headers, make_user):
    user, persona = user_and_persona
    res = client.post(
        f"/personas/{persona.persona_id}/uploads",
        files={"file": ("notes.txt", b"grandma's garden recipe", "text/plain")},
        data={"source_type": "letter_note"},
        headers=auth_headers,
    )
    assert res.status_code == 201
    blob_keys = list(fake_azure)
    assert len(blob_keys) == 1
    assert blob_keys[0].startswith("testcontainer/uploads/")

    intruder = make_user()
    from app.security import create_access_token

    intruder_headers = {"Authorization": f"Bearer {create_access_token(intruder.user_id, intruder.email)}"}
    res = client.get(f"/uploads/{res.json()['upload_id']}/status", headers=intruder_headers)
    assert res.status_code == 404


def test_azure_upload_pipeline_reads_from_blob(client, fake_azure, user_and_persona, auth_headers, monkeypatch):
    _, persona = user_and_persona
    from app.services import ingest

    monkeypatch.setattr(
        ingest.llm, "generate",
        lambda *a, **kw: '[{"title": "Garden", "text": "She loved tomatoes"}]',
    )
    res = client.post(
        f"/personas/{persona.persona_id}/uploads",
        files={"file": ("chat.txt", b"we talked about the garden at length", "text/plain")},
        data={"source_type": "chat_export"},
        headers=auth_headers,
    )
    assert res.status_code == 201
    status = client.get(f"/uploads/{res.json()['upload_id']}/status", headers=auth_headers)
    assert status.json()["status"] == "ready"


def test_azure_account_deletion_removes_blobs(client, db_session, fake_azure, user_and_persona, auth_headers):
    from app.models import EnhancedTextMemory, MendlyMessage, MendlySession, RawMemoryUpload

    user, persona = user_and_persona
    session = MendlySession(persona_id=persona.persona_id, user_id=persona.user_id)
    db_session.add(session)
    db_session.flush()
    audio_key = f"audio/{persona.persona_id}_msg.wav"
    blob_key = "uploads/orphan.wav"
    fake_azure[f"testcontainer/{audio_key}"] = b"RIFFfake"
    fake_azure[f"testcontainer/{blob_key}"] = b"RIFFfake"
    message = MendlyMessage(
        persona_id=persona.persona_id, session_id=session.session_id,
        sender="persona_ai", message_text="hi",
        voice_requested=True, voice_status="ready", voice_audio_key=audio_key,
    )
    upload = RawMemoryUpload(
        persona_id=persona.persona_id, user_id=user.user_id,
        source_type="voice_note", original_filename="orphan.wav",
        raw_s3_uri=blob_key, status="ready",
    )
    db_session.add_all([message, upload])
    db_session.commit()

    res = client.delete(f"/users/{user.user_id}", headers=auth_headers)
    assert res.status_code == 200
    assert fake_azure == {}


def test_azure_persona_deletion_removes_blobs(client, db_session, fake_azure, user_and_persona, auth_headers):
    from app.models import MendlyMessage, MendlySession, RawMemoryUpload

    user, persona = user_and_persona
    session = MendlySession(persona_id=persona.persona_id, user_id=persona.user_id)
    db_session.add(session)
    db_session.flush()
    audio_key = f"audio/{persona.persona_id}_msg.wav"
    upload_key = f"uploads/{persona.persona_id}_voice.wav"
    fake_azure[f"testcontainer/{audio_key}"] = b"a"
    fake_azure[f"testcontainer/{upload_key}"] = b"b"
    db_session.add(MendlyMessage(
        persona_id=persona.persona_id, session_id=session.session_id,
        sender="persona_ai", message_text="hi",
        voice_requested=True, voice_status="ready", voice_audio_key=audio_key,
    ))
    db_session.add(RawMemoryUpload(
        persona_id=persona.persona_id, user_id=user.user_id,
        source_type="voice_note", original_filename="voice.wav",
        raw_s3_uri=upload_key, status="ready",
    ))
    db_session.commit()

    res = client.delete(f"/personas/{persona.persona_id}", headers=auth_headers)
    assert res.status_code == 200
    assert fake_azure == {}


# ------------------------------------------------------- production guards
@pytest.fixture()
def restore_config():
    yield
    import importlib

    from app import config

    for key in ("ENV", "DEV_AUTH_BYPASS", "CORS_ORIGINS", "TTS_BACKEND", "TTS_SERVICE_TOKEN", "JWT_SECRET", "MENDALY_JWT_SECRET"):
        os.environ.pop(key, None)
    os.environ["ENV"] = "development"
    os.environ.pop("TTS_BACKEND", None)
    importlib.reload(config)


def _reload_config(monkeypatch, **env):
    import importlib

    from app import config

    for key in ("ENV", "DEV_AUTH_BYPASS", "CORS_ORIGINS", "TTS_BACKEND", "TTS_SERVICE_TOKEN", "JWT_SECRET", "MENDALY_JWT_SECRET"):
        monkeypatch.delenv(key, raising=False)
    for key, value in env.items():
        monkeypatch.setenv(key, value)
    return importlib.reload(config)


def test_production_refuses_missing_jwt_secret(monkeypatch, restore_config):
    with pytest.raises(RuntimeError, match="JWT_SECRET"):
        _reload_config(monkeypatch, ENV="production")


def test_production_refuses_dev_auth_bypass(monkeypatch, restore_config):
    with pytest.raises(RuntimeError, match="DEV_AUTH_BYPASS"):
        _reload_config(monkeypatch, ENV="production", JWT_SECRET="x" * 32, DEV_AUTH_BYPASS="true")


def test_production_refuses_remote_tts_without_token(monkeypatch, restore_config):
    with pytest.raises(RuntimeError, match="TTS_SERVICE_TOKEN"):
        _reload_config(monkeypatch, ENV="production", JWT_SECRET="x" * 32, TTS_BACKEND="remote")


def test_production_refuses_wildcard_cors(monkeypatch, restore_config):
    with pytest.raises(RuntimeError, match="CORS_ORIGINS"):
        _reload_config(monkeypatch, ENV="production", JWT_SECRET="x" * 32, CORS_ORIGINS="*")


def test_production_accepts_valid_env(monkeypatch, restore_config):
    config = _reload_config(
        monkeypatch,
        ENV="production",
        JWT_SECRET="x" * 32,
        TTS_BACKEND="remote",
        TTS_SERVICE_TOKEN="token",
        CORS_ORIGINS="https://app.example.com, https://www.example.com",
    )
    assert config.IS_PRODUCTION
    assert config.CORS_ORIGINS == ["https://app.example.com", "https://www.example.com"]


# ------------------------------------------------------------------ /health
def test_health_shape_and_ok_when_all_checks_pass(client, monkeypatch):
    monkeypatch.setattr("app.main._check_ollama", lambda: "ok")
    monkeypatch.setattr("app.main._check_tts", lambda: "ok")
    monkeypatch.setattr("app.main._check_mem0", lambda: "ok")
    monkeypatch.setattr("app.main.stt.ffmpeg_available", lambda: True)
    res = client.get("/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "ok"
    assert body["checks"]["database"] == "ok"
    assert body["checks"]["ollama"] == "ok"
    assert body["checks"]["tts"] == "ok"
    assert body["checks"]["storage"] == "ok"
    assert body["checks"]["storage_backend"] == "local"


def test_health_degraded_when_gpu_host_down(client, monkeypatch):
    monkeypatch.setattr("app.main._check_ollama", lambda: "degraded")
    monkeypatch.setattr("app.main._check_tts", lambda: "degraded")
    monkeypatch.setattr("app.main.stt.ffmpeg_available", lambda: True)
    res = client.get("/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "degraded"
    assert body["checks"]["ollama"] == "degraded"
    assert body["checks"]["database"] == "ok"


def test_health_stub_tts_is_not_degraded(client, monkeypatch):
    monkeypatch.setattr("app.main._check_ollama", lambda: "ok")
    monkeypatch.setattr("app.main.stt.ffmpeg_available", lambda: True)
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["checks"]["tts"] == "stub"


def test_health_degraded_when_db_fails(client, monkeypatch):
    from sqlalchemy.exc import SQLAlchemyError

    def boom(*args, **kwargs):
        raise SQLAlchemyError("db gone")

    monkeypatch.setattr("app.main.SessionLocal", boom)
    monkeypatch.setattr("app.main.stt.ffmpeg_available", lambda: True)
    monkeypatch.setattr("app.main._check_ollama", lambda: "ok")
    res = client.get("/health")
    assert res.status_code == 200
    body = res.json()
    assert body["status"] == "degraded"
    assert body["checks"]["database"] == "degraded"
