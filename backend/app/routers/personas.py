from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user, get_owned_persona_or_404
from ..models import ConsentSetting, MendlyMessage, Persona, PersonaConsentLog, PersonaSynthesizedProfile, RawMemoryUpload, User
from ..services.storage import delete_uri
from ..schemas import CreatePersonaRequest, VoiceToggleRequest
from ..serializers import persona_out

router = APIRouter(tags=["personas"])


@router.get("/users/{user_id}/personas")
def list_personas(user_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    if user_id != current_user.user_id:
        raise HTTPException(status_code=404, detail="User not found")
    rows = db.query(Persona).filter(Persona.user_id == current_user.user_id).order_by(Persona.created_at.desc()).all()
    return [persona_out(p) for p in rows]


@router.post("/users/{user_id}/personas", status_code=201)
def create_persona(user_id: str, payload: CreatePersonaRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    if user_id != current_user.user_id:
        raise HTTPException(status_code=404, detail="User not found")
    draft = payload.draft
    consent = payload.consent
    name = draft.name.strip()
    consent_verified = bool(consent.owns_data_rights and consent.acknowledges_ai_not_real_person)

    persona = Persona(
        user_id=current_user.user_id,
        display_name=name,
        relationship_label=draft.relationship,
        description=draft.reason,
        personality_configuration={
            "tone": draft.normalized_tone(),
            "formality": draft.formality,
            "humour": draft.humour,
            "memoryDepth": draft.memoryDepth,
            "phrases": draft.normalized_phrases(),
            "avoidTopics": draft.avoidTopics,
            "noInventedFacts": draft.noInventedFacts,
            "alwaysLabelAI": draft.alwaysLabelAI if draft.alwaysLabelAI is not None else True,
            "timeLimitMin": draft.normalized_time_limit_min(),
        },
        avatar_initial=(name[:1] or "?").upper(),
        consent_verified=consent_verified,
    )
    db.add(persona)
    db.flush()

    db.add(PersonaConsentLog(
        persona_id=persona.persona_id,
        user_id=current_user.user_id,
        owns_data_rights=consent.owns_data_rights,
        acknowledges_ai_not_real_person=consent.acknowledges_ai_not_real_person,
    ))

    tone = draft.normalized_tone()
    phrases = draft.normalized_phrases()
    time_limit_min = draft.normalized_time_limit_min()
    speaking_style = f"tone={tone}; formality={draft.formality}; humour={draft.humour}"
    if phrases:
        speaking_style += f"; phrases={', '.join(phrases[:8])}"
    db.add(PersonaSynthesizedProfile(
        persona_id=persona.persona_id,
        core_system_prompt=f"You are {name}, the user's {draft.relationship}. Speak in character.",
        speaking_style_summary=speaking_style,
        tone=tone,
        formality=str(draft.formality) if draft.formality is not None else None,
        humour=str(draft.humour) if draft.humour is not None else None,
        memory_depth=str(draft.memoryDepth) if draft.memoryDepth is not None else None,
        avoid_topics=draft.avoidTopics,
        time_limit_min=time_limit_min,
    ))

    db.commit()
    db.refresh(persona)
    return persona_out(persona)


@router.get("/personas/{persona_id}/voice")
def get_persona_voice(persona_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    persona = get_owned_persona_or_404(db, persona_id, current_user)
    consent = db.query(ConsentSetting).filter(ConsentSetting.user_id == current_user.user_id).first()
    user_voice_consent = bool(consent and consent.voice)
    return {
        "persona_id": persona.persona_id,
        "is_voice_enabled": persona.is_voice_enabled,
        "consent_verified": persona.consent_verified,
        "user_voice_consent": user_voice_consent,
        "voice_reply_allowed": persona.is_voice_enabled and user_voice_consent,
    }


@router.post("/personas/{persona_id}/voice")
def set_persona_voice(persona_id: str, payload: VoiceToggleRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    persona = get_owned_persona_or_404(db, persona_id, current_user)
    persona.is_voice_enabled = payload.enabled
    db.commit()
    return persona_out(persona)


@router.delete("/personas/{persona_id}")
def delete_persona(persona_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    persona = get_owned_persona_or_404(db, persona_id, current_user)
    doomed = [
        u.raw_s3_uri
        for u in db.query(RawMemoryUpload).filter(RawMemoryUpload.persona_id == persona_id).all()
        if u.raw_s3_uri
    ]
    doomed += [
        row[0]
        for row in db.query(MendlyMessage.voice_audio_key).filter(
            MendlyMessage.persona_id == persona_id,
            MendlyMessage.voice_audio_key.isnot(None),
        ).all()
    ]
    db.delete(persona)
    db.commit()
    for uri in doomed:
        delete_uri(uri)
    return True
