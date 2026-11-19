from datetime import datetime, timezone
import logging

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user, get_owned_persona_or_404
from ..models import EnhancedTextMemory, Persona, User
from ..schemas import ApproveMemoriesRequest
from ..serializers import memory_out
from ..services import memory as memory_service

logger = logging.getLogger("mendaly.memories")

router = APIRouter(tags=["memories"])


@router.get("/users/{user_id}/memories")
def list_memories(user_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    if user_id != current_user.user_id:
        raise HTTPException(status_code=404, detail="User not found")
    rows = (
        db.query(EnhancedTextMemory)
        .join(Persona, Persona.persona_id == EnhancedTextMemory.persona_id)
        .filter(Persona.user_id == current_user.user_id, EnhancedTextMemory.approved_for_llm_training.is_(True))
        .order_by(EnhancedTextMemory.approved_at.desc())
        .all()
    )
    return [memory_out(m) for m in rows]


@router.post("/personas/{persona_id}/memories/approve")
def approve_memories(persona_id: str, payload: ApproveMemoriesRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    get_owned_persona_or_404(db, persona_id, current_user)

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

    discarded = []
    if options.get("discard_rest"):
        keep = {
            m.memory_id for m in approved if getattr(m, "memory_id", None)
        }
        doomed = (
            db.query(EnhancedTextMemory)
            .filter(
                EnhancedTextMemory.persona_id == persona_id,
                EnhancedTextMemory.approved_for_llm_training.is_(False),
                EnhancedTextMemory.upload_id.isnot(None),
            )
            .all()
        )
        upload_ids_touched = {m.upload_id for m in approved}
        for m in doomed:
            if m.upload_id in upload_ids_touched and m.memory_id not in keep:
                discarded.append(m.memory_id)
                db.delete(m)

    db.commit()
    for m in approved:
        db.refresh(m)

    for m in approved:
        text = f"{m.context_prompt or ''}\n{m.persona_response or ''}".strip()
        if not text:
            continue
        try:
            memory_service.add(persona_id, text)
        except Exception:
            logger.warning("Mem0 add failed for memory %s", m.memory_id, exc_info=True)

    return [memory_out(m) for m in approved]


@router.delete("/memories/{memory_id}")
def revoke_memory(memory_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    m = (
        db.query(EnhancedTextMemory)
        .join(Persona, Persona.persona_id == EnhancedTextMemory.persona_id)
        .filter(EnhancedTextMemory.memory_id == memory_id, Persona.user_id == current_user.user_id)
        .first()
    )
    if not m:
        raise HTTPException(status_code=404, detail="Memory not found")
    db.delete(m)
    db.commit()
    return True
