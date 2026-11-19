from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Persona, PersonaConsentLog, PersonaSynthesizedProfile, User
from ..schemas import CreatePersonaRequest
from ..serializers import persona_out

router = APIRouter(tags=["personas"])


def get_persona_or_404(db: Session, persona_id: str) -> Persona:
    persona = db.query(Persona).filter(Persona.persona_id == persona_id).first()
    if not persona:
        raise HTTPException(status_code=404, detail="Persona not found")
    return persona


@router.get("/users/{user_id}/personas")
def list_personas(user_id: str, db: Session = Depends(get_db)):
    if not db.query(User).filter(User.user_id == user_id).first():
        raise HTTPException(status_code=404, detail="User not found")
    rows = db.query(Persona).filter(Persona.user_id == user_id).order_by(Persona.created_at.desc()).all()
    return [persona_out(p) for p in rows]


@router.post("/users/{user_id}/personas", status_code=201)
def create_persona(user_id: str, payload: CreatePersonaRequest, db: Session = Depends(get_db)):
    if not db.query(User).filter(User.user_id == user_id).first():
        raise HTTPException(status_code=404, detail="User not found")
    draft = payload.draft
    consent = payload.consent
    name = draft.name.strip()
    consent_verified = bool(consent.owns_data_rights and consent.acknowledges_ai_not_real_person)

    persona = Persona(
        user_id=user_id,
        display_name=name,
        relationship_label=draft.relationship,
        avatar_initial=(name[:1] or "?").upper(),
        consent_verified=consent_verified,
    )
    db.add(persona)
    db.flush()

    db.add(PersonaConsentLog(
        persona_id=persona.persona_id,
        user_id=user_id,
        owns_data_rights=consent.owns_data_rights,
        acknowledges_ai_not_real_person=consent.acknowledges_ai_not_real_person,
    ))

    db.add(PersonaSynthesizedProfile(
        persona_id=persona.persona_id,
        core_system_prompt=f"You are {name}, the user's {draft.relationship}. Speak in character.",
        speaking_style_summary=f"tone={draft.tone}; formality={draft.formality}; humour={draft.humour}",
        tone=str(draft.tone) if draft.tone is not None else None,
        formality=str(draft.formality) if draft.formality is not None else None,
        humour=str(draft.humour) if draft.humour is not None else None,
        memory_depth=str(draft.memoryDepth) if draft.memoryDepth is not None else None,
        avoid_topics=draft.avoidTopics,
        time_limit_min=draft.timeLimitMin,
    ))

    db.commit()
    db.refresh(persona)
    return persona_out(persona)


@router.delete("/personas/{persona_id}")
def delete_persona(persona_id: str, db: Session = Depends(get_db)):
    persona = get_persona_or_404(db, persona_id)
    db.delete(persona)
    db.commit()
    return True
