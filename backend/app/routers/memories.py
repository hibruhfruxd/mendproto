from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import EnhancedTextMemory, Persona, User
from ..schemas import ApproveMemoriesRequest
from ..serializers import memory_out

router = APIRouter(tags=["memories"])


@router.get("/users/{user_id}/memories")
def list_memories(user_id: str, db: Session = Depends(get_db)):
    if not db.query(User).filter(User.user_id == user_id).first():
        raise HTTPException(status_code=404, detail="User not found")
    rows = (
        db.query(EnhancedTextMemory)
        .join(Persona, Persona.persona_id == EnhancedTextMemory.persona_id)
        .filter(Persona.user_id == user_id, EnhancedTextMemory.approved_for_llm_training.is_(True))
        .order_by(EnhancedTextMemory.approved_at.desc())
        .all()
    )
    return [memory_out(m) for m in rows]


@router.post("/personas/{persona_id}/memories/approve")
def approve_memories(persona_id: str, payload: ApproveMemoriesRequest, db: Session = Depends(get_db)):
    persona = db.query(Persona).filter(Persona.persona_id == persona_id).first()
    if not persona:
        raise HTTPException(status_code=404, detail="Persona not found")

    options = payload.options or {}

    def scrub(text):
        if not text:
            return text
        if options.get("hideDates"):
            import re

            text = re.sub(r"\b\d{1,4}[-/]\d{1,2}([-/]\d{1,4})?\b", "[date hidden]", text)
        return text

    approved = []
    now = datetime.now(timezone.utc)
    for item in payload.items:
        if item.memory_id:
            m = db.query(EnhancedTextMemory).filter(
                EnhancedTextMemory.memory_id == item.memory_id,
                EnhancedTextMemory.persona_id == persona_id,
            ).first()
            if not m:
                continue
            m.approved_for_llm_training = True
            m.approved_at = now
            approved.append(m)
        else:
            m = EnhancedTextMemory(
                persona_id=persona_id,
                source_type=item.source_type,
                context_prompt=scrub(item.title),
                persona_response=scrub(item.persona_response),
                approved_for_llm_training=True,
                approved_at=now,
            )
            db.add(m)
            approved.append(m)
    db.commit()
    for m in approved:
        db.refresh(m)
    return [memory_out(m) for m in approved]


@router.delete("/memories/{memory_id}")
def revoke_memory(memory_id: str, db: Session = Depends(get_db)):
    m = db.query(EnhancedTextMemory).filter(EnhancedTextMemory.memory_id == memory_id).first()
    if not m:
        raise HTTPException(status_code=404, detail="Memory not found")
    db.delete(m)
    db.commit()
    return True
