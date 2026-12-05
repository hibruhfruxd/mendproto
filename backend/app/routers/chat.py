import json
import logging
import os

from datetime import datetime, timezone

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from fastapi import Response
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from .. import config
from ..database import get_db, SessionLocal
from ..deps import get_current_user, get_owned_persona_or_404, require_persona_voice_access
from ..models import MendlyMessage, MendlySession, Persona, User
from ..persona_engine import generate_reply
from ..schemas import ChatRequest
from ..serializers import message_out
from ..services import memory as memory_service, tts, storage as storage_module
from .audio import _transcribe_audio_record

logger = logging.getLogger("mendaly.chat")

router = APIRouter(tags=["chat"])


def get_or_create_session(db: Session, persona: Persona) -> MendlySession:
    session = (
        db.query(MendlySession)
        .filter(MendlySession.persona_id == persona.persona_id, MendlySession.user_id == persona.user_id)
        .order_by(MendlySession.created_at.desc())
        .first()
    )
    if not session:
        session = MendlySession(persona_id=persona.persona_id, user_id=persona.user_id)
        db.add(session)
        db.flush()
    return session


def _set_voice_status(message_id: str, status: str) -> None:
    db = SessionLocal()
    try:
        message = db.query(MendlyMessage).filter(MendlyMessage.message_id == message_id).first()
        if message is not None:
            message.voice_status = status
            db.commit()
    except Exception:
        logger.warning("could not persist voice_status=%s for message %s", status, message_id, exc_info=True)
    finally:
        db.close()


def _resolve_reference_audio_for_tts(reference_audio: str) -> tuple[str, str | None]:
    """Return a local file path usable by tts.speak and optional temp path to cleanup."""
    if os.path.exists(reference_audio):
        return reference_audio, None
    storage = storage_module.get_storage()
    try:
        data = storage.read(reference_audio)
    except Exception as exc:
        raise RuntimeError(f"Could not read reference audio: {reference_audio}") from exc
    import tempfile
    ext = os.path.splitext(reference_audio)[1] or ".wav"
    fd, tmp = tempfile.mkstemp(suffix=ext)
    os.close(fd)
    with open(tmp, "wb") as f:
        f.write(data)
    return tmp, tmp


def _synth_voice_and_store(persona_id: str, text: str, reference_audio: str, audio_key: str, status_key: str, message_id: str) -> None:
    storage = storage_module.get_storage()
    tmp_path = None
    try:
        local_ref, tmp_path = _resolve_reference_audio_for_tts(reference_audio)
        audio, fmt = tts.speak(text, local_ref, language=None)
        final_key = f"audio/{message_id}.{(fmt or 'wav').lstrip('.')}"
        storage.save(final_key, audio)
        storage.write_text(status_key, json.dumps({"status": "ready", "format": fmt or "wav", "audio_key": final_key}))
        db = SessionLocal()
        try:
            message = db.query(MendlyMessage).filter(MendlyMessage.message_id == message_id).first()
            if message is not None:
                message.voice_status = "ready"
                message.voice_audio_key = final_key
                db.commit()
        finally:
            db.close()
        logger.info("voice synthesis stored for message key %s", final_key)
    except Exception as exc:
        logger.exception("voice synthesis failed")
        storage.write_text(status_key, json.dumps({"status": "failed", "error": str(exc)[:500]}))
        _set_voice_status(message_id, "failed")
    finally:
        if tmp_path and os.path.exists(tmp_path):
            try:
                os.remove(tmp_path)
            except OSError:
                pass


@router.get("/personas/{persona_id}/messages")
def list_messages(persona_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    get_owned_persona_or_404(db, persona_id, current_user)
    rows = (
        db.query(MendlyMessage)
        .filter(MendlyMessage.persona_id == persona_id)
        .order_by(MendlyMessage.created_at.asc())
        .all()
    )
    return [message_out(m) for m in rows]


@router.get("/personas/{persona_id}/messages/{message_id}/audio")
def message_audio(persona_id: str, message_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    get_owned_persona_or_404(db, persona_id, current_user)
    message = (
        db.query(MendlyMessage)
        .filter(MendlyMessage.message_id == message_id, MendlyMessage.persona_id == persona_id)
        .first()
    )
    if not message:
        raise HTTPException(status_code=404, detail="Message not found")

    storage = storage_module.get_storage()
    status_key = f"audio/{message_id}.status"
    status_text = storage.read_text(status_key)
    status = None
    if status_text:
        try:
            status = json.loads(status_text)
        except json.JSONDecodeError:
            status = {"status": "failed", "error": "corrupt status file"}
    if status and status.get("status") == "failed":
        return Response(status_code=503, content=json.dumps({"status": "failed", "error": status.get("error")}), media_type="application/json")

    audio_key = (status or {}).get("audio_key") or message.voice_audio_key or f"audio/{message_id}.wav"
    if not storage.exists(audio_key):
        if message.voice_requested:
            return Response(status_code=202, content=json.dumps({"status": "processing"}), media_type="application/json")
        raise HTTPException(status_code=404, detail="Audio not found")
    fmt = ((status or {}).get("format") or audio_key.rsplit(".", 1)[-1] or "wav").lower()
    media = "audio/wav" if fmt == "wav" else f"audio/{fmt}"
    return StreamingResponse(storage.iter_read(audio_key), media_type=media)


@router.get("/personas/{persona_id}/messages/{message_id}/audio/status")
def message_audio_status(persona_id: str, message_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    get_owned_persona_or_404(db, persona_id, current_user)
    message = (
        db.query(MendlyMessage)
        .filter(MendlyMessage.message_id == message_id, MendlyMessage.persona_id == persona_id)
        .first()
    )
    if not message:
        raise HTTPException(status_code=404, detail="Message not found")
    if not message.voice_requested:
        return {"message_id": message_id, "status": "not_requested"}

    storage = storage_module.get_storage()
    result = {"message_id": message_id, "status": message.voice_status or "processing"}
    status_text = storage.read_text(f"audio/{message_id}.status")
    if status_text:
        try:
            file_status = json.loads(status_text)
        except json.JSONDecodeError:
            file_status = {"status": "failed", "error": "corrupt status file"}
        if file_status.get("status") == "failed":
            result["status"] = "failed"
            if file_status.get("error"):
                result["error"] = file_status["error"]
        elif file_status.get("status") == "ready":
            result["status"] = "ready"
            if file_status.get("format"):
                result["format"] = file_status["format"]
    if result.get("status") == "ready":
        result["audio_url"] = f"/personas/{persona_id}/messages/{message_id}/audio"
    return result


@router.post("/personas/{persona_id}/chat")
def send_message(persona_id: str, payload: ChatRequest, background_tasks: BackgroundTasks, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    persona = get_owned_persona_or_404(db, persona_id, current_user)

    if len(payload.text) > config.CHAT_MAX_MESSAGE_CHARS:
        raise HTTPException(
            status_code=413,
            detail=f"Message text is too long ({len(payload.text)} characters). "
                   f"The limit is {config.CHAT_MAX_MESSAGE_CHARS} characters (set CHAT_MAX_MESSAGE_CHARS to change).",
        )

    reference_audio = None
    if payload.voice:
        persona, reference_audio = require_persona_voice_access(db, persona_id, current_user)

    session = get_or_create_session(db, persona)

    history_rows = (
        db.query(MendlyMessage)
        .filter(MendlyMessage.persona_id == persona_id)
        .order_by(MendlyMessage.created_at.desc())
        .limit(8)
        .all()
    )
    history_rows.reverse()
    history = [
        {"role": "user" if msg.sender == "user" else "assistant", "content": msg.message_text}
        for msg in history_rows
    ]

    now = datetime.now(timezone.utc)
    db.add(MendlyMessage(
        persona_id=persona_id,
        session_id=session.session_id,
        sender="user",
        message_text=payload.text,
        created_at=now,
    ))

    reply = generate_reply(db, persona, payload.text, history=history)

    voice_requested = bool(payload.voice and reference_audio is not None)
    if voice_requested:
        voice_status = "unavailable" if config.TTS_BACKEND == "disabled" else "processing"
    else:
        voice_status = None

    ai_message = MendlyMessage(
        persona_id=persona_id,
        session_id=session.session_id,
        sender="persona_ai",
        message_text=reply,
        voice_requested=voice_requested,
        voice_status=voice_status,
        created_at=datetime.now(timezone.utc),
    )
    db.add(ai_message)
    persona.last_talked_at = datetime.now(timezone.utc)
    db.commit()

    background_tasks.add_task(
        memory_service.add,
        persona_id,
        [{"role": "user", "content": payload.text}, {"role": "assistant", "content": reply}],
    )

    response = {"reply": reply, "message_id": ai_message.message_id}
    if payload.voice and reference_audio is not None:
        if config.TTS_BACKEND == "disabled":
            logger.warning("voice requested but TTS_BACKEND=disabled — returning text only")
            response["voice"] = {"status": "unavailable", "reason": "TTS is disabled (TTS_BACKEND=disabled)"}
        else:
            audio_key = f"audio/{ai_message.message_id}.pending"
            status_key = f"audio/{ai_message.message_id}.status"
            ai_message.voice_audio_key = audio_key
            db.commit()
            storage = storage_module.get_storage()
            storage.write_text(status_key, json.dumps({"status": "processing"}))
            background_tasks.add_task(_synth_voice_and_store, persona_id, reply, reference_audio, audio_key, status_key, ai_message.message_id)
            response["voice"] = {
                "status": "processing",
                "message_id": ai_message.message_id,
                "audio_url": f"/personas/{persona_id}/messages/{ai_message.message_id}/audio",
                "status_url": f"/personas/{persona_id}/messages/{ai_message.message_id}/audio/status",
            }
    return response
