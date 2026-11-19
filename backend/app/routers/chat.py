import json
import logging

from datetime import datetime, timezone

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from fastapi import Response
from sqlalchemy.orm import Session

from .. import config
from ..database import get_db
from ..deps import get_current_user, get_owned_persona_or_404, require_persona_voice_access
from ..models import MendlyMessage, MendlySession, Persona, User
from ..persona_engine import generate_reply
from ..schemas import ChatRequest
from ..serializers import message_out
from ..services import memory as memory_service, tts, storage as storage_module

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


def _synth_voice_and_store(persona_id: str, text: str, reference_audio: str, audio_key: str, status_key: str) -> None:
    storage = storage_module.get_storage()
    try:
        audio, fmt = tts.speak(text, reference_audio, language=None)
        storage.save(audio_key, audio)
        storage.write_text(status_key, json.dumps({"status": "ready", "format": fmt}))
        logger.info("voice synthesis stored for message key %s", audio_key)
    except Exception as exc:
        logger.exception("voice synthesis failed")
        storage.write_text(status_key, json.dumps({"status": "failed", "error": str(exc)[:500]}))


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
    audio_key = f"audio/{message_id}.wav"
    status_key = f"audio/{message_id}.status"
    status_text = storage.read_text(status_key)
    if status_text is None:
        return Response(status_code=202, content=json.dumps({"status": "processing"}), media_type="application/json")
    try:
        status = json.loads(status_text)
    except json.JSONDecodeError:
        status = {"status": "failed", "error": "corrupt status file"}
    if status.get("status") == "failed":
        return Response(status_code=503, content=json.dumps({"status": "failed", "error": status.get("error")}), media_type="application/json")
    if not storage.exists(audio_key):
        return Response(status_code=202, content=json.dumps({"status": "processing"}), media_type="application/json")
    return Response(content=storage.read(audio_key), media_type="audio/wav")


@router.post("/personas/{persona_id}/chat")
def send_message(persona_id: str, payload: ChatRequest, background_tasks: BackgroundTasks, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    persona = get_owned_persona_or_404(db, persona_id, current_user)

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

    ai_message = MendlyMessage(
        persona_id=persona_id,
        session_id=session.session_id,
        sender="persona_ai",
        message_text=reply,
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

    response = {"reply": reply}
    if payload.voice and reference_audio is not None:
        if config.TTS_BACKEND == "disabled":
            logger.warning("voice requested but TTS_BACKEND=disabled — returning text only")
            response["voice"] = {"status": "unavailable", "reason": "TTS is disabled (TTS_BACKEND=disabled)"}
        else:
            audio_key = f"audio/{ai_message.message_id}.wav"
            status_key = f"audio/{ai_message.message_id}.status"
            storage = storage_module.get_storage()
            storage.write_text(status_key, json.dumps({"status": "processing"}))
            background_tasks.add_task(_synth_voice_and_store, persona_id, reply, reference_audio, audio_key, status_key)
            response["voice"] = {
                "status": "processing",
                "audio_url": f"/personas/{persona_id}/messages/{ai_message.message_id}/audio",
            }
    return response
