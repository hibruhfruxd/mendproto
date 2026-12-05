from fastapi import APIRouter, BackgroundTasks, Depends, File, Form, HTTPException, Request, UploadFile
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from pathlib import Path

from ..database import SessionLocal, get_db
from ..deps import get_current_user
from ..models import AudioRecord, ConsentSetting, Conversation, EnhancedTextMemory, Persona
from ..services.local_storage import delete_file, save_bytes, validate_audio_upload
from ..services import memory as memory_service
from ..services import stt

router = APIRouter(prefix="/api/audio", tags=["audio"])


def _owned(db: Session, audio_id: str, user_id: str) -> AudioRecord:
    row = db.query(AudioRecord).filter(AudioRecord.id == audio_id, AudioRecord.user_id == user_id).first()
    if not row: raise HTTPException(status_code=404, detail="Audio not found")
    return row


def _audio_out(r: AudioRecord) -> dict:
    return {
        "id": r.id, "user_id": r.user_id, "persona_id": r.persona_id, "conversation_id": r.conversation_id,
        "file_path": r.file_path, "original_filename": r.original_filename, "stored_filename": r.stored_filename,
        "mime_type": r.mime_type, "file_size": r.file_size, "duration": r.duration,
        "transcript": r.transcript, "transcription_status": r.transcription_status,
        "transcription_error": getattr(r, "transcription_error", None),
        "transcription_attempts": getattr(r, "transcription_attempts", 0) or 0,
        "last_transcription_at": r.last_transcription_at.isoformat() if getattr(r, "last_transcription_at", None) else None,
        "transcribed_at": r.transcribed_at.isoformat() if getattr(r, "transcribed_at", None) else None,
        "created_at": r.created_at.isoformat() if r.created_at else None,
        "updated_at": r.updated_at.isoformat() if r.updated_at else None,
    }


def _now():
    from datetime import datetime, timezone
    return datetime.now(timezone.utc)


def _ingest_audio_transcript(db: Session, row: AudioRecord) -> dict | None:
    """Create approved memory from transcript and index in Chroma (Mem0). Idempotent per audio id."""
    if not row.persona_id:
        return None
    consent = db.query(ConsentSetting).filter(ConsentSetting.user_id == row.user_id).first()
    if consent is not None and not consent.store_memories:
        return {"skipped": True, "reason": "store_memories_disabled"}
    text = (row.transcript or "").strip()
    if not text:
        return None
    # Idempotent by audio_id stored in metadata
    existing = (
        db.query(EnhancedTextMemory)
        .filter(EnhancedTextMemory.persona_id == row.persona_id, EnhancedTextMemory.source_type == "audio_transcript")
        .all()
    )
    for m in existing:
        meta = m.metadata_json or {}
        if isinstance(meta, dict) and meta.get("audio_id") == row.id:
            return {"memory_id": m.memory_id, "deduped": True}
    title = (row.original_filename or "Audio note").strip()[:200] or "Audio note"
    meta = {"audio_id": row.id, "source": "audio_transcript", "chroma_indexed": False}
    mem = EnhancedTextMemory(
        user_id=row.user_id,
        persona_id=row.persona_id,
        conversation_id=row.conversation_id,
        source_type="audio_transcript",
        title=title,
        content=text,
        context_prompt=title,
        persona_response=text,
        memory_type="audio_transcript",
        approved_for_llm_training=True,
        approved_at=_now(),
        metadata_json=meta,
    )
    try:
        db.add(mem)
        db.commit()
    except Exception:
        db.rollback()
        # race: try to find existing
        existing2 = (
            db.query(EnhancedTextMemory)
            .filter(EnhancedTextMemory.persona_id == row.persona_id, EnhancedTextMemory.source_type == "audio_transcript")
            .all()
        )
        for m in existing2:
            mm = m.metadata_json or {}
            if isinstance(mm, dict) and mm.get("audio_id") == row.id:
                return {"memory_id": m.memory_id, "deduped": True}
        raise
    db.refresh(mem)
    try:
        ok = memory_service.add(row.persona_id, f"{title}\n{text}", metadata={"memory_id": mem.memory_id, "user_id": row.user_id, "audio_id": row.id})
        mm = dict(mem.metadata_json or {})
        mm["chroma_indexed"] = bool(ok)
        if not ok:
            mm["chroma_index_error"] = "memory_service.add returned False"
        mem.metadata_json = mm
        db.commit()
    except Exception as e:
        mm = dict(mem.metadata_json or {})
        mm["chroma_indexed"] = False
        mm["chroma_index_error"] = str(e)[:500]
        mem.metadata_json = mm
        try:
            db.commit()
        except Exception:
            db.rollback()
    return {"memory_id": mem.memory_id, "deduped": False}


def _transcribe_audio_record(audio_id: str, force: bool = False) -> dict:
    db = SessionLocal()
    tmp_wav = None
    try:
        row = db.query(AudioRecord).filter(AudioRecord.id == audio_id).first()
        if not row: return {"ok": False, "error": "not found"}
        if not row.file_path or not Path(row.file_path).exists():
            row.transcription_status = "failed"; row.transcription_error = "audio file missing"; row.last_transcription_at=_now(); row.updated_at=_now(); db.commit()
            return {"ok": False, "error": row.transcription_error}
        # If already completed and not forcing, still try to ingest memory if missing (idempotent)
        if row.transcription_status == "completed" and row.transcript and not force:
            ingest_res = None
            if row.persona_id and (row.transcript or "").strip():
                try:
                    ingest_res = _ingest_audio_transcript(db, row)
                except Exception:
                    ingest_res = {"error": "memory_ingest_failed"}
            return {"ok": True, "status": "completed", "transcript": row.transcript, "deduped": True, "memory": ingest_res}
        row.transcription_status = "processing"; row.transcription_error = None; row.transcription_attempts = int(row.transcription_attempts or 0) + 1; row.last_transcription_at=_now(); row.updated_at=_now(); db.commit()
        try:
            if not stt.ffmpeg_available():
                raise RuntimeError("ffmpeg not available; install ffmpeg and set FFMPEG_PATH")
            src = row.file_path
            ext = Path(src).suffix.lower()
            wav_src = src
            if ext != ".wav":
                import tempfile, os
                fd, tmp_wav = tempfile.mkstemp(suffix=".wav"); os.close(fd)
                stt.convert_to_wav16k(src, tmp_wav)
                wav_src = tmp_wav
            result = stt.transcribe(wav_src)
            text = (result or {}).get("text", "").strip()
            row.transcript = text
            row.transcription_status = "completed" if text else "empty"
            row.transcription_error = None
            row.transcribed_at = _now() if text else None
            row.updated_at = _now()
            db.commit()
            ingest_res = None
            if row.transcription_status == "completed" and row.persona_id and text:
                try:
                    ingest_res = _ingest_audio_transcript(db, row)
                except Exception:
                    ingest_res = {"error": "memory_ingest_failed"}
            return {"ok": True, "status": row.transcription_status, "transcript": row.transcript, "memory": ingest_res}
        except Exception as e:
            db.rollback()
            row = db.query(AudioRecord).filter(AudioRecord.id == audio_id).first()
            if row:
                row.transcription_status = "failed"
                row.transcription_error = str(e)[:1000]
                row.last_transcription_at = _now(); row.updated_at=_now()
                db.commit()
            return {"ok": False, "status": "failed", "error": str(e)}
        finally:
            if tmp_wav:
                try: Path(tmp_wav).unlink(missing_ok=True)
                except Exception: pass
    finally:
        db.close()


@router.post("/upload")
async def upload_audio(background_tasks: BackgroundTasks, persona_id: str | None = Form(None), conversation_id: str | None = Form(None), transcribe: bool = Form(True), file: UploadFile = File(...), db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    if persona_id:
        persona = db.query(Persona).filter(Persona.persona_id == persona_id, Persona.user_id == current_user.user_id).first()
        if not persona: raise HTTPException(status_code=404, detail="Persona not found")
    if conversation_id:
        conv = db.query(Conversation).filter(Conversation.id == conversation_id, Conversation.user_id == current_user.user_id).first()
        if not conv: raise HTTPException(status_code=404, detail="Conversation not found")
    content = await file.read()
    validate_audio_upload(file.filename, content, file.content_type)
    meta = save_bytes(current_user.user_id, persona_id, "audio", file.filename, content)
    duration = None
    try:
        duration = stt.probe_duration_seconds(meta["file_path"])
    except Exception:
        duration = None
    row = AudioRecord(user_id=current_user.user_id, persona_id=persona_id, conversation_id=conversation_id,
                      file_path=meta["file_path"], original_filename=meta["original_filename"], stored_filename=meta["stored_filename"],
                      mime_type=file.content_type or meta["mime_type"], file_size=meta["file_size"], duration=duration,
                      transcription_status="uploaded" if transcribe else "skipped")
    db.add(row)
    db.commit(); db.refresh(row)
    if transcribe:
        # durable: mark queued before background processing
        row.transcription_status = "queued"
        row.updated_at = _now()
        db.commit()
        background_tasks.add_task(_transcribe_audio_record, row.id)
    return _audio_out(row)


@router.get("/")
def list_audio(persona_id: str | None = None, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    q = db.query(AudioRecord).filter(AudioRecord.user_id == current_user.user_id)
    if persona_id: q = q.filter(AudioRecord.persona_id == persona_id)
    rows = q.order_by(AudioRecord.created_at.desc()).all()
    return [_audio_out(r) for r in rows]


@router.get("/{audio_id}")
def get_audio(audio_id: str, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    return _audio_out(_owned(db, audio_id, current_user.user_id))


@router.get("/{audio_id}/stream")
def stream_audio(audio_id: str, request: Request, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    row = _owned(db, audio_id, current_user.user_id)
    path = Path(row.file_path)
    if not path.exists(): raise HTTPException(status_code=404, detail="Audio file missing")
    size = path.stat().st_size
    rng = request.headers.get("range")
    start, end = 0, size - 1
    status = 200
    if rng and rng.startswith("bytes="):
        try:
            part = rng.replace("bytes=", "").split("-")[0]
            start = int(part)
            status = 206
        except Exception:
            start = 0
    def iter_file():
        with open(path, "rb") as f:
            f.seek(start)
            remaining = end - start + 1
            while remaining > 0:
                chunk = f.read(min(65536, remaining))
                if not chunk: break
                remaining -= len(chunk)
                yield chunk
    headers = {"Accept-Ranges": "bytes", "Content-Length": str(end - start + 1)}
    if status == 206:
        headers["Content-Range"] = f"bytes {start}-{end}/{size}"
    return StreamingResponse(iter_file(), status_code=status, media_type=row.mime_type or "audio/mpeg", headers=headers)


@router.delete("/{audio_id}")
def delete_audio(audio_id: str, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    row = _owned(db, audio_id, current_user.user_id)
    path = row.file_path
    db.delete(row)
    db.commit()
    delete_file(path)
    return {"ok": True}


@router.get("/{audio_id}/transcript")
def get_transcript(audio_id: str, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    row = _owned(db, audio_id, current_user.user_id)
    return {"id": row.id, "transcription_status": row.transcription_status, "transcript": row.transcript, "transcription_error": getattr(row,"transcription_error",None), "transcription_attempts": getattr(row,"transcription_attempts",0) or 0, "last_transcription_at": row.last_transcription_at.isoformat() if getattr(row,"last_transcription_at",None) else None}

@router.post("/{audio_id}/transcribe")
def transcribe_audio(audio_id: str, force: bool = True, db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    """Retry/start transcription. Default force=True to allow retrying failed/empty jobs."""
    row = _owned(db, audio_id, current_user.user_id)
    # If failed, allow retry regardless of force intent
    if row.transcription_status == "failed":
        force = True
    result = _transcribe_audio_record(row.id, force=force)
    db.refresh(row)
    return {"audio": _audio_out(row), "result": result}
