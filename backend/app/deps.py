from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

import os
from pathlib import Path

from .config import AUDIO_EXTENSIONS
from .database import get_db
from .models import ConsentSetting, Persona, RawMemoryUpload, User
from .security import decode_access_token

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if credentials is None:
        raise HTTPException(status_code=401, detail="Authentication required")
    token = credentials.credentials
    try:
        payload = decode_access_token(token)
    except Exception:
        raise HTTPException(status_code=401, detail="Invalid or expired token")
    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid token payload")
    user = db.query(User).filter(User.user_id == user_id).first()
    if not user:
        raise HTTPException(status_code=401, detail="User not found")
    return user


def get_owned_persona_or_404(db: Session, persona_id: str, user: User) -> Persona:
    persona = (
        db.query(Persona)
        .filter(Persona.persona_id == persona_id, Persona.user_id == user.user_id)
        .first()
    )
    if not persona:
        raise HTTPException(status_code=404, detail="Persona not found")
    return persona


def find_reference_audio(db: Session, persona_id: str) -> str | None:
    """Latest uploaded audio file for this persona that still exists on disk."""
    rows = (
        db.query(RawMemoryUpload)
        .filter(RawMemoryUpload.persona_id == persona_id, RawMemoryUpload.raw_s3_uri.isnot(None))
        .order_by(RawMemoryUpload.created_at.desc())
        .all()
    )
    for upload in rows:
        uri = upload.raw_s3_uri or ""
        ext = Path(uri).suffix.lower().lstrip(".")
        if ext in AUDIO_EXTENSIONS and os.path.exists(uri):
            return uri
    return None


def require_persona_voice_access(db: Session, persona_id: str, user: User) -> tuple[Persona, str]:
    """Enforce server-side voice consent + ownership; return (persona, reference_audio_path).

    404 when the persona doesn't exist / isn't the caller's;
    403 when voice consent is missing (persona-level or user-level);
    404 when no usable reference audio was uploaded for this persona.
    """
    persona = get_owned_persona_or_404(db, persona_id, user)
    if not persona.is_voice_enabled:
        raise HTTPException(status_code=403, detail="Voice replies are not enabled for this persona. Enable voice consent for the persona first.")
    consent = db.query(ConsentSetting).filter(ConsentSetting.user_id == user.user_id).first()
    if not consent or not consent.voice:
        raise HTTPException(status_code=403, detail="Voice consent not granted in your consent settings.")
    reference = find_reference_audio(db, persona.persona_id)
    if not reference:
        raise HTTPException(status_code=404, detail="No uploaded voice reference for this persona. Upload an audio file first.")
    return persona, reference
