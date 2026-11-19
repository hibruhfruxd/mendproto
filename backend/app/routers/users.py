from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from ..database import get_db
from ..deps import get_current_user
from ..models import ConsentSetting, Persona, PrivacySetting, RawMemoryUpload, User
from ..schemas import ConsentPrefs

router = APIRouter(prefix="/users", tags=["users"])


def get_owned_user_or_404(user_id: str, current_user: User) -> User:
    if user_id != current_user.user_id:
        raise HTTPException(status_code=404, detail="User not found")
    return current_user


@router.put("/{user_id}/consent")
def save_consent(user_id: str, payload: ConsentPrefs, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    get_owned_user_or_404(user_id, current_user)
    row = db.query(ConsentSetting).filter(ConsentSetting.user_id == user_id).first()
    if not row:
        row = ConsentSetting(user_id=user_id)
        db.add(row)
    row.store_memories = payload.storeMemories
    row.voice = payload.voice
    row.persona_sharing = payload.personaSharing
    row.improve = payload.improve
    db.commit()
    return {}


@router.put("/{user_id}/privacy")
def update_privacy(user_id: str, payload: dict[str, Any], db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    get_owned_user_or_404(user_id, current_user)
    row = db.query(PrivacySetting).filter(PrivacySetting.user_id == user_id).first()
    if not row:
        row = PrivacySetting(user_id=user_id, settings=payload)
        db.add(row)
    else:
        row.settings = {**(row.settings or {}), **payload}
    db.commit()
    return True


@router.delete("/{user_id}")
def delete_account(user_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    get_owned_user_or_404(user_id, current_user)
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
        try:
            Path(uri).unlink(missing_ok=True)
        except OSError:
            pass
    return True


@router.post("/{user_id}/export")
def export_data(user_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    get_owned_user_or_404(user_id, current_user)
    return True
