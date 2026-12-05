import logging
import urllib.request
from datetime import datetime, timezone

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text

from . import config
from .database import init_db, SessionLocal
from .routers import admin, audio, auth, chat, memories, personas, uploads, users
from .seed import seed_if_empty
from .services import stt, storage as storage_module
from .services import memory as memory_service

logger = logging.getLogger("mendaly.main")

app = FastAPI(title="Mendaly API", version="0.4.0")

if not stt.ffmpeg_available():
    logger.error(
        "ffmpeg not found on PATH (checked FFMPEG_PATH=%s). Audio uploads will fail "
        "with a clear error; install ffmpeg or set FFMPEG_PATH.",
        config.FFMPEG_PATH,
    )

app.add_middleware(
    CORSMiddleware,
    allow_origins=config.CORS_ORIGINS,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

init_db()
seed_if_empty()


def _recover_stale_jobs():
    """Mark jobs left in in-flight states after a restart as failed/retryable (no in-memory queue survives restart)."""
    from .models import AudioRecord, RawMemoryUpload
    db = SessionLocal()
    try:
        now = datetime.now(timezone.utc)
        # Audio
        for r in db.query(AudioRecord).filter(AudioRecord.transcription_status.in_(["queued", "processing"])).all():
            r.transcription_status = "failed"
            r.transcription_error = (r.transcription_error or "")[:800] + " | recovered: server restarted while job was in-flight"
            r.last_transcription_at = now
            r.updated_at = now
        # Upload ingest
        for u in db.query(RawMemoryUpload).filter(RawMemoryUpload.status.in_(["queued", "transcribing", "extracting"])).all():
            u.status = "failed"
            u.error_message = (u.error_message or "")[:1800] + " | recovered: server restarted while job was in-flight"
        db.commit()
    except Exception:
        logger.exception("stale job recovery failed")
        try:
            db.rollback()
        except Exception:
            pass
    finally:
        db.close()


_recover_stale_jobs()

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(personas.router)
app.include_router(memories.router)
app.include_router(uploads.router)
app.include_router(chat.router)
app.include_router(audio.router)
app.include_router(admin.router)


def _check_db() -> str:
    try:
        db = SessionLocal()
        try:
            db.execute(text("SELECT 1"))
            return "ok"
        finally:
            db.close()
    except Exception:
        logger.warning("health: database check failed", exc_info=True)
        return "degraded"


def _check_ollama() -> str:
    try:
        req = urllib.request.Request(f"{config.OLLAMA_BASE_URL}/api/tags", method="GET")
        with urllib.request.urlopen(req, timeout=config.HEALTH_TIMEOUT) as res:
            res.read(512)
        return "ok"
    except Exception:
        logger.info("health: Ollama unreachable at %s", config.OLLAMA_BASE_URL)
        return "degraded"


def _check_tts() -> str:
    if config.TTS_BACKEND == "remote":
        try:
            req = urllib.request.Request(f"{config.TTS_SERVICE_URL}/health", method="GET")
            with urllib.request.urlopen(req, timeout=config.HEALTH_TIMEOUT) as res:
                res.read(512)
            return "ok"
        except Exception:
            logger.info("health: TTS service unreachable at %s", config.TTS_SERVICE_URL)
            return "degraded"
    if config.TTS_BACKEND == "disabled":
        return "disabled"
    return "stub"


def _check_chroma() -> str:
    try:
        config.CHROMA_PATH.mkdir(parents=True, exist_ok=True)
        return "ok"
    except OSError:
        logger.warning("health: Chroma path not writable: %s", config.CHROMA_PATH)
        return "degraded"


def _check_mem0() -> str:
    if memory_service._mem0 is not None:
        return "ok"
    if memory_service._mem0_failed:
        return "degraded"
    return "not_initialized"


@app.get("/health")
def health():
    storage = storage_module.get_storage()
    checks = {
        "database": _check_db(),
        "ollama": _check_ollama(),
        "tts": _check_tts(),
        "ffmpeg": "ok" if stt.ffmpeg_available() else "missing",
        "storage_backend": config.STORAGE_BACKEND,
        "storage": storage.ping(),
        "chroma": _check_chroma(),
        "mem0": _check_mem0(),
    }
    degraded_keys = [
        key
        for key, value in checks.items()
        if value == "degraded" or (key == "ffmpeg" and value == "missing")
    ]
    status = "degraded" if degraded_keys else "ok"
    return {"status": status, "checks": checks}
