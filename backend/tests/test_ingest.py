import os

import pytest

from app import config
from app.models import EnhancedTextMemory, RawMemoryUpload
from app.services import ingest


def _make_upload(db_session, persona, tmp_path, filename="chat.txt", content=b"hello world, this is a garden story", source_type="chat_export"):
    src = tmp_path / filename
    src.write_bytes(content)
    upload = RawMemoryUpload(
        persona_id=persona.persona_id,
        user_id=persona.user_id,
        source_type=source_type,
        original_filename=filename,
        raw_s3_uri=str(src),
        status="queued",
    )
    db_session.add(upload)
    db_session.commit()
    db_session.refresh(upload)
    return upload


def test_text_upload_happy_path(monkeypatch, db_session, user_and_persona, tmp_path):
    user, persona = user_and_persona
    upload = _make_upload(db_session, persona, tmp_path)

    monkeypatch.setattr(
        ingest.llm, "generate",
        lambda *a, **kw: '[{"title": "Garden call", "text": "She asked about tomatoes"}]',
    )
    ingest.run_upload_job(upload.upload_id)

    db_session.expire_all()
    row = db_session.query(RawMemoryUpload).filter(RawMemoryUpload.upload_id == upload.upload_id).first()
    assert row.status == "ready"
    assert row.error_message is None

    candidates = db_session.query(EnhancedTextMemory).filter(EnhancedTextMemory.upload_id == upload.upload_id).all()
    assert len(candidates) == 1
    assert candidates[0].context_prompt == "Garden call"
    assert candidates[0].approved_for_llm_training is False
    assert candidates[0].persona_id == persona.persona_id


def test_extraction_failure_marks_failed(monkeypatch, db_session, user_and_persona, tmp_path):
    user, persona = user_and_persona
    upload = _make_upload(db_session, persona, tmp_path)

    monkeypatch.setattr(ingest.llm, "generate", lambda *a, **kw: "not json at all")
    ingest.run_upload_job(upload.upload_id)

    db_session.expire_all()
    row = db_session.query(RawMemoryUpload).filter(RawMemoryUpload.upload_id == upload.upload_id).first()
    assert row.status == "failed"
    assert "extracting" in row.error_message


def test_audio_transcription_failure_marks_failed(monkeypatch, db_session, user_and_persona, tmp_path):
    user, persona = user_and_persona
    upload = _make_upload(db_session, persona, tmp_path, filename="voice.wav", content=b"RIFFfake", source_type="voice_note")

    def boom(*a, **kw):
        raise RuntimeError("ffmpeg not found (FFMPEG_PATH='ffmpeg')")

    monkeypatch.setattr(ingest.stt, "convert_to_wav16k", boom)
    ingest.run_upload_job(upload.upload_id)

    db_session.expire_all()
    row = db_session.query(RawMemoryUpload).filter(RawMemoryUpload.upload_id == upload.upload_id).first()
    assert row.status == "failed"
    assert "transcribing" in row.error_message
    assert "ffmpeg" in row.error_message


def test_audio_happy_path_temp_file_deleted(monkeypatch, db_session, user_and_persona, tmp_path):
    user, persona = user_and_persona
    upload = _make_upload(db_session, persona, tmp_path, filename="voice.wav", content=b"RIFFfake", source_type="voice_note")

    monkeypatch.setattr(ingest.stt, "convert_to_wav16k", lambda src, dst: open(dst, "wb").close())
    monkeypatch.setattr(ingest.stt, "wav16k_duration_seconds", lambda path: 3.0)
    monkeypatch.setattr(
        ingest.stt, "transcribe",
        lambda path: {"text": "Ammi singing a ghazal while making chai", "language": "ur", "segments": []},
    )
    monkeypatch.setattr(
        ingest.llm, "generate",
        lambda *a, **kw: '[{"title": "Ghazal evening", "text": "She sang while making chai"}]',
    )
    ingest.run_upload_job(upload.upload_id)

    db_session.expire_all()
    row = db_session.query(RawMemoryUpload).filter(RawMemoryUpload.upload_id == upload.upload_id).first()
    assert row.status == "ready"

    leftovers = list(config.UPLOAD_DIR.glob("*.wav"))
    assert leftovers == []


def test_empty_text_marks_failed(monkeypatch, db_session, user_and_persona, tmp_path):
    user, persona = user_and_persona
    upload = _make_upload(db_session, persona, tmp_path, filename="empty.txt", content=b"")
    ingest.run_upload_job(upload.upload_id)

    db_session.expire_all()
    row = db_session.query(RawMemoryUpload).filter(RawMemoryUpload.upload_id == upload.upload_id).first()
    assert row.status == "failed"
    assert "no text" in row.error_message


def test_duration_limit_marks_failed(monkeypatch, db_session, user_and_persona, tmp_path):
    user, persona = user_and_persona
    upload = _make_upload(db_session, persona, tmp_path, filename="long.wav", content=b"RIFFfake", source_type="voice_note")

    monkeypatch.setattr(ingest.stt, "convert_to_wav16k", lambda src, dst: open(dst, "wb").close())
    monkeypatch.setattr(ingest.stt, "wav16k_duration_seconds", lambda path: 99999.0)
    ingest.run_upload_job(upload.upload_id)

    db_session.expire_all()
    row = db_session.query(RawMemoryUpload).filter(RawMemoryUpload.upload_id == upload.upload_id).first()
    assert row.status == "failed"
    assert "duration" in row.error_message


def test_audio_route_extension_rejected(monkeypatch, client, user_and_persona, auth_headers):
    user, persona = user_and_persona
    res = client.post(
        f"/personas/{persona.persona_id}/uploads",
        files={"file": ("evil.exe", b"MZ", "application/octet-stream")},
        data={"source_type": "voice_note"},
        headers=auth_headers,
    )
    assert res.status_code == 415


def test_route_size_rejected(monkeypatch, client, user_and_persona, auth_headers):
    user, persona = user_and_persona
    monkeypatch.setattr("app.routers.uploads.config.UPLOAD_MAX_BYTES", 16)
    res = client.post(
        f"/personas/{persona.persona_id}/uploads",
        files={"file": ("big.wav", b"x" * 64, "audio/wav")},
        data={"source_type": "voice_note"},
        headers=auth_headers,
    )
    assert res.status_code == 413


def test_route_duration_rejected_via_probe(monkeypatch, client, user_and_persona, auth_headers, tmp_path):
    user, persona = user_and_persona
    monkeypatch.setattr("app.routers.uploads.stt.probe_duration_seconds", lambda path: 99999.0)
    res = client.post(
        f"/personas/{persona.persona_id}/uploads",
        files={"file": ("long.wav", b"RIFF" + b"0" * 100, "audio/wav")},
        data={"source_type": "voice_note"},
        headers=auth_headers,
    )
    assert res.status_code == 413


def test_route_happy_path_end_to_end(monkeypatch, client, user_and_persona, auth_headers):
    user, persona = user_and_persona
    monkeypatch.setattr(
        ingest.llm, "generate",
        lambda *a, **kw: '[{"title": "T", "text": "A nice memory"}]',
    )
    res = client.post(
        f"/personas/{persona.persona_id}/uploads",
        files={"file": ("chat.txt", "we talked about the garden".encode(), "text/plain")},
        data={"source_type": "chat_export"},
        headers=auth_headers,
    )
    assert res.status_code == 201
    assert res.json()["status"] == "queued"

    from app.database import SessionLocal
    from app.models import RawMemoryUpload as Up

    db = SessionLocal()
    try:
        row = db.query(Up).filter(Up.upload_id == res.json()["upload_id"]).first()
        assert row.status == "ready"
    finally:
        db.close()

    candidates = client.get(f"/uploads/{res.json()['upload_id']}/candidates", headers=auth_headers).json()
    assert len(candidates) == 1


def test_approve_pushes_to_mem0_and_discards_rest(monkeypatch, client, user_and_persona, auth_headers, db_session, tmp_path):
    from unittest.mock import MagicMock

    user, persona = user_and_persona
    upload = _make_upload(db_session, persona, tmp_path)

    mem0_add = MagicMock(return_value=True)
    monkeypatch.setattr("app.routers.memories.memory_service.add", mem0_add)

    m1 = EnhancedTextMemory(persona_id=persona.persona_id, upload_id=upload.upload_id, source_type="chat_export", context_prompt="keep", persona_response="keep me", approved_for_llm_training=False)
    m2 = EnhancedTextMemory(persona_id=persona.persona_id, upload_id=upload.upload_id, source_type="chat_export", context_prompt="drop", persona_response="reject me", approved_for_llm_training=False)
    db_session.add_all([m1, m2])
    db_session.commit()
    db_session.refresh(m1)
    db_session.refresh(m2)

    res = client.post(
        f"/personas/{persona.persona_id}/memories/approve",
        json={"items": [{"memory_id": m1.memory_id}], "options": {"discard_rest": True}},
        headers=auth_headers,
    )
    assert res.status_code == 200
    assert len(res.json()) == 1
    mem0_add.assert_called_once()
    assert mem0_add.call_args.args[0] == persona.persona_id

    remaining = db_session.query(EnhancedTextMemory).filter(EnhancedTextMemory.upload_id == upload.upload_id).all()
    assert [m.context_prompt for m in remaining] == ["keep"]



