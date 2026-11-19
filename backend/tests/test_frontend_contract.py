"""Tests for the frontend-contract gaps closed 2026-11-19.

Endpoints under test:
- GET /users/me
- GET /personas/{persona_id}/voice
- POST /personas/{persona_id}/chat  (text length limit, CHAT_MAX_MESSAGE_CHARS)
- GET /personas/{persona_id}/messages/{message_id}/audio/status
"""

import json

from app.models import MendlyMessage, MendlySession, RawMemoryUpload


def _token(user):
    from app.security import create_access_token

    return f"Bearer {create_access_token(user.user_id, user.email)}"


def _add_reference(db_session, persona, tmp_path):
    import wave

    path = tmp_path / f"{persona.persona_id}_ref.wav"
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


def _enable_voice(client, persona, headers):
    res = client.post(f"/personas/{persona.persona_id}/voice", json={"enabled": True}, headers=headers)
    assert res.status_code == 200
    res = client.put(
        f"/users/{persona.user_id}/consent",
        json={"storeMemories": True, "voice": True, "personaSharing": False, "improve": False},
        headers=headers,
    )
    assert res.status_code == 200


def _make_message(db_session, persona, voice_requested=False, voice_status=None, voice_audio_key=None):
    session = MendlySession(persona_id=persona.persona_id, user_id=persona.user_id)
    db_session.add(session)
    db_session.flush()
    message = MendlyMessage(
        persona_id=persona.persona_id,
        session_id=session.session_id,
        sender="persona_ai",
        message_text="voice reply text",
        voice_requested=voice_requested,
        voice_status=voice_status,
        voice_audio_key=voice_audio_key,
    )
    db_session.add(message)
    db_session.commit()
    db_session.refresh(message)
    return message


def test_users_me_returns_current_user(client, user_and_persona, auth_headers):
    user, _ = user_and_persona
    res = client.get("/users/me", headers=auth_headers)
    assert res.status_code == 200
    body = res.json()
    assert body["user_id"] == user.user_id
    assert body["email"] == user.email
    assert body["full_name"] == user.full_name
    assert "password_hash" not in body
    assert "ethics_policy_accepted" in body
    assert "created_at" in body


def test_users_me_requires_auth(client):
    res = client.get("/users/me")
    assert res.status_code == 401


def test_voice_consent_read_defaults(client, user_and_persona, auth_headers):
    _, persona = user_and_persona
    res = client.get(f"/personas/{persona.persona_id}/voice", headers=auth_headers)
    assert res.status_code == 200
    assert res.json() == {
        "persona_id": persona.persona_id,
        "is_voice_enabled": False,
        "consent_verified": False,
        "user_voice_consent": False,
        "voice_reply_allowed": False,
    }


def test_voice_consent_read_reflects_persona_and_user_consent(client, user_and_persona, auth_headers):
    user, persona = user_and_persona
    _enable_voice(client, persona, auth_headers)
    res = client.get(f"/personas/{persona.persona_id}/voice", headers=auth_headers)
    assert res.status_code == 200
    body = res.json()
    assert body["is_voice_enabled"] is True
    assert body["user_voice_consent"] is True
    assert body["voice_reply_allowed"] is True


def test_voice_consent_read_foreign_user_404(client, make_user, user_and_persona, auth_headers):
    _, persona = user_and_persona
    intruder = make_user()
    res = client.get(f"/personas/{persona.persona_id}/voice", headers={"Authorization": _token(intruder)})
    assert res.status_code == 404


def test_voice_consent_read_requires_auth(client, user_and_persona):
    _, persona = user_and_persona
    res = client.get(f"/personas/{persona.persona_id}/voice")
    assert res.status_code == 401


def test_voice_chat_persists_metadata_visible_in_list_messages(client, db_session, user_and_persona, auth_headers, tmp_path):
    user, persona = user_and_persona
    _enable_voice(client, persona, auth_headers)
    _add_reference(db_session, persona, tmp_path)

    res = client.post(
        f"/personas/{persona.persona_id}/chat",
        json={"text": "hello", "voice": True},
        headers=auth_headers,
    )
    assert res.status_code == 200

    messages = client.get(f"/personas/{persona.persona_id}/messages", headers=auth_headers).json()
    ai = next(m for m in messages if m["sender"] == "persona_ai")
    assert ai["voice"]["requested"] is True
    assert ai["voice"]["status"] == "ready"
    assert ai["voice"]["audio_url"] == f"/personas/{persona.persona_id}/messages/{ai['id']}/audio"

    user_msg = next(m for m in messages if m["sender"] == "user")
    assert user_msg["voice"]["requested"] is False
    assert user_msg["voice"]["audio_url"] is None


def test_voice_unavailable_when_tts_disabled(client, db_session, user_and_persona, auth_headers, tmp_path, monkeypatch):
    user, persona = user_and_persona
    _enable_voice(client, persona, auth_headers)
    _add_reference(db_session, persona, tmp_path)
    monkeypatch.setattr("app.config.TTS_BACKEND", "disabled")

    res = client.post(
        f"/personas/{persona.persona_id}/chat",
        json={"text": "hello", "voice": True},
        headers=auth_headers,
    )
    assert res.status_code == 200
    assert res.json()["voice"]["status"] == "unavailable"

    messages = client.get(f"/personas/{persona.persona_id}/messages", headers=auth_headers).json()
    ai = next(m for m in messages if m["sender"] == "persona_ai")
    assert ai["voice"]["requested"] is True
    assert ai["voice"]["status"] == "unavailable"
    assert ai["voice"]["audio_url"] is None

    status = client.get(f"/personas/{persona.persona_id}/messages/{ai['id']}/audio/status", headers=auth_headers)
    assert status.json() == {"message_id": ai["id"], "status": "unavailable"}


def test_plain_text_chat_voice_not_requested(client, user_and_persona, auth_headers):
    _, persona = user_and_persona
    res = client.post(
        f"/personas/{persona.persona_id}/chat",
        json={"text": "hello"},
        headers=auth_headers,
    )
    assert res.status_code == 200

    messages = client.get(f"/personas/{persona.persona_id}/messages", headers=auth_headers).json()
    ai = next(m for m in messages if m["sender"] == "persona_ai")
    assert ai["voice"] == {"requested": False, "status": None, "audio_url": None}


def test_chat_text_too_long_returns_413_with_limit(client, user_and_persona, auth_headers, monkeypatch):
    _, persona = user_and_persona
    monkeypatch.setattr("app.config.CHAT_MAX_MESSAGE_CHARS", 5)
    res = client.post(
        f"/personas/{persona.persona_id}/chat",
        json={"text": "123456"},
        headers=auth_headers,
    )
    assert res.status_code == 413
    detail = res.json()["detail"]
    assert "6 characters" in detail
    assert "5" in detail


def test_chat_text_too_long_writes_no_message(client, db_session, user_and_persona, auth_headers, monkeypatch):
    _, persona = user_and_persona
    monkeypatch.setattr("app.config.CHAT_MAX_MESSAGE_CHARS", 5)
    res = client.post(
        f"/personas/{persona.persona_id}/chat",
        json={"text": "way too long for the limit"},
        headers=auth_headers,
    )
    assert res.status_code == 413
    rows = db_session.query(MendlyMessage).filter(MendlyMessage.persona_id == persona.persona_id).all()
    assert rows == []


def test_chat_text_at_limit_is_accepted(client, user_and_persona, auth_headers, monkeypatch):
    _, persona = user_and_persona
    monkeypatch.setattr("app.config.CHAT_MAX_MESSAGE_CHARS", 5)
    res = client.post(
        f"/personas/{persona.persona_id}/chat",
        json={"text": "12345"},
        headers=auth_headers,
    )
    assert res.status_code == 200


def test_audio_status_processing_while_voice_pending(client, db_session, user_and_persona, auth_headers):
    _, persona = user_and_persona
    message = _make_message(db_session, persona, voice_requested=True, voice_status="processing", voice_audio_key=f"audio/msg_pending.wav")
    res = client.get(f"/personas/{persona.persona_id}/messages/{message.message_id}/audio/status", headers=auth_headers)
    assert res.status_code == 200
    assert res.headers["content-type"].startswith("application/json")
    assert res.json() == {"message_id": message.message_id, "status": "processing"}


def test_audio_status_not_requested_for_plain_message(client, db_session, user_and_persona, auth_headers):
    _, persona = user_and_persona
    message = _make_message(db_session, persona)
    res = client.get(f"/personas/{persona.persona_id}/messages/{message.message_id}/audio/status", headers=auth_headers)
    assert res.status_code == 200
    assert res.json() == {"message_id": message.message_id, "status": "not_requested"}


def test_audio_status_ready_after_voice_chat(client, db_session, user_and_persona, auth_headers, tmp_path):
    user, persona = user_and_persona
    _enable_voice(client, persona, auth_headers)
    _add_reference(db_session, persona, tmp_path)

    res = client.post(
        f"/personas/{persona.persona_id}/chat",
        json={"text": "hello", "voice": True},
        headers=auth_headers,
    )
    assert res.status_code == 200
    audio_url = res.json()["voice"]["audio_url"]
    message_id = audio_url.rsplit("/", 2)[-2]

    status = client.get(f"/personas/{persona.persona_id}/messages/{message_id}/audio/status", headers=auth_headers)
    assert status.status_code == 200
    assert status.json()["status"] == "ready"
    assert status.json()["message_id"] == message_id

    # Existing audio download endpoint keeps working
    audio = client.get(audio_url, headers=auth_headers)
    assert audio.status_code == 200
    assert audio.headers["content-type"] == "audio/wav"
    assert audio.content[:4] == b"RIFF"


def test_audio_status_failed_reports_error(client, db_session, user_and_persona, auth_headers):
    _, persona = user_and_persona
    message = _make_message(
        db_session, persona,
        voice_requested=True, voice_status="failed", voice_audio_key="audio/x.wav",
    )
    from app.services import storage as storage_module

    storage_module.get_storage().write_text(
        f"audio/{message.message_id}.status",
        json.dumps({"status": "failed", "error": "boom"}),
    )
    res = client.get(f"/personas/{persona.persona_id}/messages/{message.message_id}/audio/status", headers=auth_headers)
    assert res.status_code == 200
    assert res.json()["status"] == "failed"
    assert res.json()["error"] == "boom"


def test_audio_status_foreign_user_404(client, db_session, make_user, user_and_persona, auth_headers):
    _, persona = user_and_persona
    message = _make_message(db_session, persona)
    intruder = make_user()
    res = client.get(
        f"/personas/{persona.persona_id}/messages/{message.message_id}/audio/status",
        headers={"Authorization": _token(intruder)},
    )
    assert res.status_code == 404


def test_audio_status_missing_message_404(client, user_and_persona, auth_headers):
    _, persona = user_and_persona
    res = client.get(f"/personas/{persona.persona_id}/messages/msg_doesnotexist/audio/status", headers=auth_headers)
    assert res.status_code == 404


def test_audio_status_requires_auth(client, db_session, user_and_persona):
    _, persona = user_and_persona
    message = _make_message(db_session, persona)
    res = client.get(f"/personas/{persona.persona_id}/messages/{message.message_id}/audio/status")
    assert res.status_code == 401
