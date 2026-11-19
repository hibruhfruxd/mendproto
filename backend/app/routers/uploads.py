import hashlib
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from ..config import UPLOAD_DIR
from ..database import get_db
from ..deps import get_current_user, get_owned_persona_or_404
from ..models import EnhancedTextMemory, Persona, RawMemoryUpload, User
from ..serializers import memory_out

router = APIRouter(tags=["uploads"])

PIPELINE_STAGES = [
    (0, "uploaded"),
    (2, "queued"),
    (4, "extracting"),
    (6, "enhancing"),
    (8, "embedding"),
    (10, "ready_for_training"),
]


def current_stage(upload: RawMemoryUpload) -> str:
    created = upload.created_at
    if created.tzinfo is None:
        created = created.replace(tzinfo=timezone.utc)
    elapsed = (datetime.now(timezone.utc) - created).total_seconds()
    stage = PIPELINE_STAGES[0][1]
    for seconds, name in PIPELINE_STAGES:
        if elapsed >= seconds:
            stage = name
    return stage


def ensure_placeholder_candidates(db: Session, upload: RawMemoryUpload):
    existing = db.query(EnhancedTextMemory).filter(EnhancedTextMemory.upload_id == upload.upload_id).count()
    if existing:
        return
    label = upload.original_filename or upload.source_type
    for i in range(1, 4):
        db.add(EnhancedTextMemory(
            persona_id=upload.persona_id,
            upload_id=upload.upload_id,
            source_type=upload.source_type,
            context_prompt=f"Candidate memory #{i} from {label} (placeholder until the ETL pipeline is connected)",
            persona_response=f"Placeholder extracted moment #{i}",
            approved_for_llm_training=False,
        ))
    db.commit()


def get_owned_upload_or_404(db: Session, upload_id: str, user: User) -> RawMemoryUpload:
    upload = (
        db.query(RawMemoryUpload)
        .join(Persona, Persona.persona_id == RawMemoryUpload.persona_id)
        .filter(RawMemoryUpload.upload_id == upload_id, Persona.user_id == user.user_id)
        .first()
    )
    if not upload:
        raise HTTPException(status_code=404, detail="Upload not found")
    return upload


@router.post("/personas/{persona_id}/uploads", status_code=201)
async def upload_memory(
    persona_id: str,
    source_type: str = Form("letter_note"),
    file: UploadFile | None = File(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    get_owned_persona_or_404(db, persona_id, current_user)

    content = None
    file_hash = None
    safe_name = None
    if file is not None:
        content = await file.read()
        file_hash = hashlib.sha256(content).hexdigest()
        safe_name = Path(file.filename or "upload.bin").name

    upload = RawMemoryUpload(
        persona_id=persona_id,
        user_id=current_user.user_id,
        source_type=source_type,
        original_filename=safe_name,
        file_sha256_hash=file_hash,
        status="uploaded",
    )
    db.add(upload)
    db.flush()

    if content is not None:
        dest = UPLOAD_DIR / f"{upload.upload_id}_{safe_name}"
        dest.write_bytes(content)
        upload.raw_s3_uri = str(dest)

    db.commit()
    return {
        "upload_id": upload.upload_id,
        "persona_id": persona_id,
        "source_type": source_type,
        "status": upload.status,
    }


@router.get("/uploads/{upload_id}/status")
def get_upload_status(upload_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    upload = get_owned_upload_or_404(db, upload_id, current_user)
    if upload.paused:
        return {"status": upload.status, "error_message": upload.error_message}
    stage = current_stage(upload)
    if stage != upload.status:
        upload.status = stage
        db.commit()
    if stage == "ready_for_training":
        ensure_placeholder_candidates(db, upload)
    return {"status": stage, "error_message": upload.error_message}


@router.post("/uploads/{upload_id}/pause")
def pause_upload(upload_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    upload = get_owned_upload_or_404(db, upload_id, current_user)
    upload.status = current_stage(upload)
    upload.paused = True
    db.commit()
    return True


@router.get("/uploads/{upload_id}/candidates")
def get_candidates(upload_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    upload = get_owned_upload_or_404(db, upload_id, current_user)
    rows = (
        db.query(EnhancedTextMemory)
        .filter(EnhancedTextMemory.upload_id == upload_id, EnhancedTextMemory.approved_for_llm_training.is_(False))
        .all()
    )
    return [memory_out(m) for m in rows]
