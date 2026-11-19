"""Voice-reply (TTS) consent, ownership and fallback tests."""

import pytest

from app import config
from app.models import RawMemoryUpload


def _enable_voice(client, db_session, user, persona):
    res = client.post(
        f"/personas/{persona.persona_id}/voice",
        json={"enabled": True},
        headers={"Authorization": _token(user)},
    )
    assert res.status_code == 200
    assert res.json()["is_voice_enabled"] is True
    res = client.put(
        f"/users/{user.user_id}/consent",
        json={"storeMemories": True, "voice": True, "personaSharing": False, "improve": False},
        headers={"Authorization": _token(user)},
    )
    assert res.status_code == 200


def _token(user):
    from app.security import create_access_token

    return f"Bearer {create_access_token(user.user_id, user.email)}"


def _add_reference(db_session, persona):
    import wave

    path = config.UPLOAD_DIR / f"{persona.persona_id}_ref.wav"
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(16000)
        wf.writeframes(b"\x00\x00" * 1600)
    upload = RawMemoryUpload(
        persona_id=persona.persona_id,
        user_id=persona.user_id,
        source_type="voice_note",
        original_filename="ref.wav",
        raw_s3_uri=str(path),
        status="ready",
    )
    db_session.add(upload)
    db_session.commit()
    return path


def _voice_chat(client, persona, headers, text="hello"):
    return client.post(
        f"/personas/{persona.persona_id}/chat",
        json={"text": text, "voice": True},
        headers=headers,
    )


def test_voice_requires_persona_voice_enabled(client, db_session, user_and_persona, auth_headers):
    _, persona = user_and_persona
    # consent settings enabled, but persona voice flag NOT enabled
    client.put(
        f"/users/{persona.user_id}/consent",
        json={"storeMemories": True, "voice": True, "personaSharing": False, "improve": False},
        headers=auth_headers,
    )
    res = _voice_chat(client, persona, auth_headers)
    assert res.status_code == 403
    assert "not enabled for this persona" in res.json()["detail"]


def test_voice_requires_user_voice_consent(client, db_session, user_and_persona, auth_headers):
    user, persona = user_and_persona
    client.post(f"/personas/{persona.persona_id}/voice", json={"enabled": True}, headers=auth_headers)
    res = _voice_chat(client, persona, auth_headers)  # consent.voice defaults False
    assert res.status_code == 403
    assert "Voice consent not granted" in res.json()["detail"]


def test_voice_foreign_persona_404(client, db_session, make_user, user_and_persona):
    _, persona = user_and_persona
    intruder = make_user()
    res = client.post(
        f"/personas/{persona.persona_id}/chat",
        json={"text": "hi", "voice": True},
        headers={"Authorization": _token(intruder)},
    )
    assert res.status_code == 404


def test_voice_requires_reference_audio(client, db_session, user_and_persona, auth_headers):
    user, persona = user_and_persona
    _enable_voice(client, db_session, user, persona)
    res = _voice_chat(client, persona, auth_headers)
    assert res.status_code == 404
    assert "No uploaded voice reference" in res.json()["detail"]


def test_voice_happy_path_audio_pollable(client, db_session, user_and_persona, auth_headers):
    user, persona = user_and_persona
    _enable_voice(client, db_session, user, persona)
    _add_reference(db_session, persona)

    res = _voice_chat(client, persona, auth_headers)
    assert res.status_code == 200
    assert res.json()["reply"]
    voice = res.json()["voice"]
    assert voice["status"] == "processing"
    audio_url = voice["audio_url"]

    poll = client.get(audio_url, headers=auth_headers)
    assert poll.status_code == 200
    assert poll.headers["content-type"] == "audio/wav"
    assert poll.content[:4] == b"RIFF"


def test_voice_tts_failure_falls_back_to_text(client, db_session, user_and_persona, auth_headers, monkeypatch):
    user, persona = user_and_persona
    _enable_voice(client, db_session, user, persona)
    _add_reference(db_session, persona)

    from app.services import tts

    def boom(*a, **kw):
        raise tts.TTSUnavailableError("GPU exploded")

    monkeypatch.setattr(tts, "speak", boom)

    res = _voice_chat(client, persona, auth_headers)
    assert res.status_code == 200
    assert res.json()["reply"]

    poll = client.get(res.json()["voice"]["audio_url"], headers=auth_headers)
    assert poll.status_code == 503
    assert poll.json()["status"] == "failed"


def test_voice_disabled_backend_returns_text(client, db_session, user_and_persona, auth_headers, monkeypatch):
    user, persona = user_and_persona
    _enable_voice(client, db_session, user, persona)
    _add_reference(db_session, persona)

    monkeypatch.setattr(config, "TTS_BACKEND", "disabled")
    res = _voice_chat(client, persona, auth_headers)
    assert res.status_code == 200
    assert res.json()["reply"]
    assert res.json()["voice"]["status"] == "unavailable"


def test_remote_backend_error_wrapped(monkeypatch):
    import httpx

    from app.services import tts

    monkeypatch.setattr(config, "TTS_BACKEND", "remote")
    monkeypatch.setattr(config, "TTS_SERVICE_URL", "http://127.0.0.1:9")
    monkeypatch.setattr(config, "TTS_SERVICE_TOKEN", "secret")

    def boom(*a, **kw):
        raise httpx.ConnectError("connection refused")

    monkeypatch.setattr(httpx, "post", boom)
    with pytest.raises(tts.TTSUnavailableError):
        tts.speak("hello", "ref.wav")


def test_remote_backend_success(monkeypatch, tmp_path):
    import httpx

    from app.services import tts

    ref = tmp_path / "ref.wav"
    ref.write_bytes(b"RIFF")

    class FakeResponse:
        content = b"RIFFfake"
        headers = {"content-type": "audio/wav"}

        def raise_for_status(self):
            return None

    monkeypatch.setattr(config, "TTS_BACKEND", "remote")
    monkeypatch.setattr(config, "TTS_SERVICE_URL", "http://gpu:8100")
    monkeypatch.setattr(config, "TTS_SERVICE_TOKEN", "secret")
    monkeypatch.setattr(httpx, "post", lambda *a, **kw: FakeResponse())

    audio, fmt = tts.speak("hello", str(ref), language="English")
    assert audio == b"RIFFfake"
    assert fmt == "wav"
