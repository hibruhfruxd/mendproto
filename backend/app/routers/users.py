from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import Any

from ..database import get_db
from ..models import ConsentSetting, Persona, PrivacySetting, User
from ..schemas import ConsentPrefs

router = APIRouter(prefix="/users", tags=["users"])


def get_user_or_404(db: Session, user_id: str) -> User:
    user = db.query(User).filter(User.user_id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return user


@router.put("/{user_id}/consent")
def save_consent(user_id: str, payload: ConsentPrefs, db: Session = Depends(get_db)):
    get_user_or_404(db, user_id)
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
def update_privacy(user_id: str, payload: dict[str, Any], db: Session = Depends(get_db)):
    get_user_or_404(db, user_id)
    row = db.query(PrivacySetting).filter(PrivacySetting.user_id == user_id).first()
    if not row:
        row = PrivacySetting(user_id=user_id, settings=payload)
        db.add(row)
    else:
        row.settings = {**(row.settings or {}), **payload}
    db.commit()
    return True


@router.delete("/{user_id}")
def delete_account(user_id: str, db: Session = Depends(get_db)):
    user = get_user_or_404(db, user_id)
    db.query(ConsentSetting).filter(ConsentSetting.user_id == user_id).delete()
    db.query(PrivacySetting).filter(PrivacySetting.user_id == user_id).delete()
    for persona in db.query(Persona).filter(Persona.user_id == user_id).all():
        db.delete(persona)
    db.delete(user)
    db.commit()
    return True


@router.post("/{user_id}/export")
def export_data(user_id: str, db: Session = Depends(get_db)):
    get_user_or_404(db, user_id)
    return True
