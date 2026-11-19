from datetime import datetime, timezone

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import MendlyMessage, MendlySession, Persona
from ..persona_engine import generate_reply
from ..schemas import ChatRequest
from ..serializers import message_out
from ..services import memory as memory_service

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


@router.get("/personas/{persona_id}/messages")
def list_messages(persona_id: str, db: Session = Depends(get_db)):
    persona = db.query(Persona).filter(Persona.persona_id == persona_id).first()
    if not persona:
        raise HTTPException(status_code=404, detail="Persona not found")
    rows = (
        db.query(MendlyMessage)
        .filter(MendlyMessage.persona_id == persona_id)
        .order_by(MendlyMessage.created_at.asc())
        .all()
    )
    return [message_out(m) for m in rows]


@router.post("/personas/{persona_id}/chat")
def send_message(persona_id: str, payload: ChatRequest, background_tasks: BackgroundTasks, db: Session = Depends(get_db)):
    persona = db.query(Persona).filter(Persona.persona_id == persona_id).first()
    if not persona:
        raise HTTPException(status_code=404, detail="Persona not found")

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

    db.add(MendlyMessage(
        persona_id=persona_id,
        session_id=session.session_id,
        sender="persona_ai",
        message_text=reply,
        created_at=datetime.now(timezone.utc),
    ))
    persona.last_talked_at = datetime.now(timezone.utc)
    db.commit()

    background_tasks.add_task(
        memory_service.add,
        persona_id,
        [{"role": "user", "content": payload.text}, {"role": "assistant", "content": reply}],
    )
    return {"reply": reply}
