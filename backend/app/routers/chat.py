from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import MendlyMessage, MendlySession, Persona
from ..persona_engine import generate_reply
from ..schemas import ChatRequest
from ..serializers import message_out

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
def send_message(persona_id: str, payload: ChatRequest, db: Session = Depends(get_db)):
    persona = db.query(Persona).filter(Persona.persona_id == persona_id).first()
    if not persona:
        raise HTTPException(status_code=404, detail="Persona not found")

    session = get_or_create_session(db, persona)

    db.add(MendlyMessage(
        persona_id=persona_id,
        session_id=session.session_id,
        sender="user",
        message_text=payload.text,
    ))

    reply = generate_reply(db, persona, payload.text)

    db.add(MendlyMessage(
        persona_id=persona_id,
        session_id=session.session_id,
        sender="persona_ai",
        message_text=reply,
    ))
    persona.last_talked_at = datetime.now(timezone.utc)
    db.commit()
    return {"reply": reply}
