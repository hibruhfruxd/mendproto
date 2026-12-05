import logging
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user
from ..models import ConsentSetting, MendlyMessage, Persona, PrivacySetting, RawMemoryUpload, User
from ..schemas import ConsentPrefs, PrivacyPrefs
from ..serializers import user_out
from ..services.storage import delete_uri

logger = logging.getLogger("mendaly.users")

router = APIRouter(prefix="/users", tags=["users"])


def get_owned_user_or_404(user_id: str, current_user: User) -> User:
    if user_id != current_user.user_id:
        raise HTTPException(status_code=404, detail="User not found")
    return current_user


@router.get("/me")
def read_me(current_user: User = Depends(get_current_user)):
    return user_out(current_user)


@router.get("/{user_id}/consent")
def get_consent(user_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    get_owned_user_or_404(user_id, current_user)
    row = db.query(ConsentSetting).filter(ConsentSetting.user_id == user_id).first()
    if not row:
        return {"storeMemories": True, "voice": False, "personaSharing": False, "sharing": False, "improve": False}
    return {
        "storeMemories": bool(row.store_memories),
        "voice": bool(row.voice),
        "personaSharing": bool(row.persona_sharing),
        "sharing": bool(row.persona_sharing),
        "improve": bool(row.improve),
    }


@router.put("/{user_id}/consent")
def save_consent(user_id: str, payload: ConsentPrefs, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    get_owned_user_or_404(user_id, current_user)
    row = db.query(ConsentSetting).filter(ConsentSetting.user_id == user_id).first()
    if not row:
        row = ConsentSetting(user_id=user_id)
        db.add(row)
    row.store_memories = payload.storeMemories
    row.voice = payload.voice
    row.persona_sharing = payload.persona_sharing_value
    row.improve = payload.improve
    db.commit()
    return {}


@router.put("/{user_id}/privacy")
def update_privacy(user_id: str, payload: PrivacyPrefs | dict[str, Any], db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    get_owned_user_or_404(user_id, current_user)
    settings = payload.settings if isinstance(payload, PrivacyPrefs) else payload
    if not isinstance(settings, dict):
        raise HTTPException(status_code=422, detail="Privacy settings must be an object")
    row = db.query(PrivacySetting).filter(PrivacySetting.user_id == user_id).first()
    if not row:
        row = PrivacySetting(user_id=user_id, settings=settings)
        db.add(row)
    else:
        row.settings = {**(row.settings or {}), **settings}
    db.commit()
    return True


@router.delete("/{user_id}")
def delete_account(user_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    get_owned_user_or_404(user_id, current_user)
    persona_ids = [
        row[0]
        for row in db.query(Persona.persona_id).filter(Persona.user_id == user_id).all()
    ]
    voice_audio_keys = []
    if persona_ids:
        voice_audio_keys = [
            row[0]
            for row in db.query(MendlyMessage.voice_audio_key).filter(
                MendlyMessage.persona_id.in_(persona_ids),
                MendlyMessage.voice_audio_key.isnot(None),
            ).all()
        ]

    upload_uris = [
        u.raw_s3_uri
        for u in db.query(RawMemoryUpload).filter(RawMemoryUpload.user_id == user_id).all()
        if u.raw_s3_uri
    ]
    for persona in db.query(Persona).filter(Persona.user_id == user_id).all():
        db.delete(persona)
    db.query(ConsentSetting).filter(ConsentSetting.user_id == user_id).delete()
    db.query(PrivacySetting).filter(PrivacySetting.user_id == user_id).delete()
    db.delete(current_user)
    db.commit()

    for uri in upload_uris:
        delete_uri(uri)
    for key in voice_audio_keys:
        delete_uri(key)
    return True


@router.post("/{user_id}/export")
def export_data(user_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    get_owned_user_or_404(user_id, current_user)
    return True
