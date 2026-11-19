import io

import pytest
from fastapi.testclient import TestClient

from app.config import TTS_SERVICE_TOKEN
from app.main import app, get_engine

TOKEN_HEADERS = {"Authorization": f"Bearer {TTS_SERVICE_TOKEN}"}


def test_health_open():
    client = TestClient(app)
    res = client.get("/health")
    assert res.status_code == 200
    assert res.json()["status"] == "ok"


def test_synthesize_requires_token():
    client = TestClient(app)
    res = client.post(
        "/synthesize",
        data={"text": "hello"},
        files={"reference_audio": ("ref.wav", b"RIFF", "audio/wav")},
    )
    assert res.status_code == 401


def test_synthesize_wrong_token():
    client = TestClient(app)
    res = client.post(
        "/synthesize",
        data={"text": "hello"},
        files={"reference_audio": ("ref.wav", b"RIFF", "audio/wav")},
        headers={"Authorization": "Bearer nope"},
    )
    assert res.status_code == 401


def test_synthesize_success_mock_engine():
    client = TestClient(app)
    res = client.post(
        "/synthesize",
        data={"text": "Namaste, chai ban gayi hai.", "language": "Hindi"},
        files={"reference_audio": ("ref.wav", b"RIFF....", "audio/wav")},
        headers=TOKEN_HEADERS,
    )
    assert res.status_code == 200
    assert res.headers["content-type"].startswith("audio/")
    assert res.content[:4] == b"RIFF"


def test_synthesize_empty_text_400():
    client = TestClient(app)
    res = client.post(
        "/synthesize",
        data={"text": "   "},
        files={"reference_audio": ("ref.wav", b"RIFF", "audio/wav")},
        headers=TOKEN_HEADERS,
    )
    assert res.status_code == 400


def test_synthesize_engine_failure_500(monkeypatch):
    import app.main as server_main

    class BoomEngine:
        def synthesize(self, text, reference_audio_path, language=None):
            raise RuntimeError("model exploded")

    monkeypatch.setattr(server_main, "_engine", BoomEngine())
    client = TestClient(app)
    res = client.post(
        "/synthesize",
        data={"text": "hello"},
        files={"reference_audio": ("ref.wav", b"RIFF", "audio/wav")},
        headers=TOKEN_HEADERS,
    )
    assert res.status_code == 500
    assert "model exploded" in res.json()["detail"]
