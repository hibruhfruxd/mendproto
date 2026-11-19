import hashlib
import os
import tempfile
from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from .. import config
from ..database import get_db
from ..deps import get_current_user, get_owned_persona_or_404
from ..models import EnhancedTextMemory, Persona, RawMemoryUpload, User
from ..serializers import memory_out
from ..services import ingest, stt
from ..services import storage as storage_module

router = APIRouter(tags=["uploads"])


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
    background_tasks: BackgroundTasks,
    source_type: str = Form("letter_note"),
    file: UploadFile | None = File(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    get_owned_persona_or_404(db, persona_id, current_user)

    content = None
    file_hash = None
    safe_name = None
    ext = None
    if file is not None:
        safe_name = Path(file.filename or "upload.bin").name
        ext = Path(safe_name).suffix.lower().lstrip(".")
        if ext not in config.ALLOWED_UPLOAD_EXTENSIONS:
            raise HTTPException(
                status_code=415,
                detail=f"Unsupported file type '.{ext or 'unknown'}'. Allowed: {', '.join(config.ALLOWED_UPLOAD_EXTENSIONS)}",
            )
        content = await file.read()
        if len(content) > config.UPLOAD_MAX_BYTES:
            raise HTTPException(
                status_code=413,
                detail=f"File too large ({len(content)} bytes). Limit is {config.UPLOAD_MAX_BYTES} bytes.",
            )
        file_hash = hashlib.sha256(content).hexdigest()

    upload = RawMemoryUpload(
        persona_id=persona_id,
        user_id=current_user.user_id,
        source_type=source_type,
        original_filename=safe_name,
        file_sha256_hash=file_hash,
        status="queued",
    )
    db.add(upload)
    db.flush()

    dest = None
    stored_uri = None
    if content is not None:
        if config.STORAGE_BACKEND == "azure":
            stored_uri = storage_module.get_storage().save(f"uploads/{upload.upload_id}_{safe_name}", content)
        else:
            dest = config.UPLOAD_DIR / f"{upload.upload_id}_{safe_name}"
            dest.write_bytes(content)
            stored_uri = str(dest)
        upload.raw_s3_uri = stored_uri

    if content is not None and ext in config.AUDIO_EXTENSIONS:
        probe_path = str(dest) if dest is not None else None
        temp_probe = None
        if probe_path is None:
            with tempfile.NamedTemporaryFile(suffix=Path(safe_name).suffix or ".bin", delete=False) as tmp:
                tmp.write(content)
                temp_probe = tmp.name
            probe_path = temp_probe
        try:
            duration = stt.probe_duration_seconds(probe_path)
        finally:
            if temp_probe:
                try:
                    os.unlink(temp_probe)
                except OSError:
                    pass
        if duration is not None and duration > config.UPLOAD_MAX_DURATION_SECONDS:
            db.rollback()
            try:
                if dest is not None:
                    dest.unlink(missing_ok=True)
                elif stored_uri:
                    storage_module.get_storage().delete(stored_uri)
            except OSError:
                pass
            raise HTTPException(
                status_code=413,
                detail=f"Audio duration {duration:.0f}s exceeds limit of {config.UPLOAD_MAX_DURATION_SECONDS:.0f}s.",
            )

    db.commit()
    background_tasks.add_task(ingest.run_upload_job, upload.upload_id)
    return {
        "upload_id": upload.upload_id,
        "persona_id": persona_id,
        "source_type": source_type,
        "status": "queued",
    }


@router.get("/uploads/{upload_id}/status")
def get_upload_status(upload_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    upload = get_owned_upload_or_404(db, upload_id, current_user)
    return {"status": upload.status, "error_message": upload.error_message}


@router.post("/uploads/{upload_id}/pause")
def pause_upload(upload_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    upload = get_owned_upload_or_404(db, upload_id, current_user)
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
