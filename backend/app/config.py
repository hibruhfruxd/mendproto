import logging
import os
import secrets
from pathlib import Path

logger = logging.getLogger("mendaly.config")

BASE_DIR = Path(__file__).resolve().parent.parent
ROOT_DIR = BASE_DIR.parent

ENV = os.getenv("ENV", "development").strip().lower()
IS_PRODUCTION = ENV == "production"

DATA_DIR = Path(os.getenv("DATA_DIR", BASE_DIR / "data"))
STORAGE_DIR = Path(os.getenv("STORAGE_DIR", BASE_DIR / "storage"))
AUDIO_STORAGE_DIR = Path(os.getenv("AUDIO_STORAGE_DIR", STORAGE_DIR / "audio"))
IMAGE_STORAGE_DIR = Path(os.getenv("IMAGE_STORAGE_DIR", STORAGE_DIR / "images"))
DOCUMENT_STORAGE_DIR = Path(os.getenv("DOCUMENT_STORAGE_DIR", STORAGE_DIR / "documents"))
TEMP_STORAGE_DIR = Path(os.getenv("TEMP_STORAGE_DIR", STORAGE_DIR / "temporary"))
UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", STORAGE_DIR / "uploads"))
CHROMA_PATH = Path(os.getenv("CHROMA_PATH", STORAGE_DIR / "chroma"))
MEM0_HISTORY_PATH = Path(os.getenv("MEM0_HISTORY_PATH", STORAGE_DIR / "mem0_history.db"))

for _p in [DATA_DIR, STORAGE_DIR, AUDIO_STORAGE_DIR, IMAGE_STORAGE_DIR, DOCUMENT_STORAGE_DIR, TEMP_STORAGE_DIR, UPLOAD_DIR, CHROMA_PATH]:
    _p.mkdir(parents=True, exist_ok=True)

_legacy_db = BASE_DIR / "mendaly.db"
_default_db = DATA_DIR / "mendaly.db"
_env_db = os.getenv("DATABASE_URL")
if _env_db:
    DATABASE_URL = _env_db
else:
    # Preserve existing installs: prefer legacy location if present, else use data dir.
    if _legacy_db.exists() and not _default_db.exists():
        DATABASE_URL = f"sqlite:///{_legacy_db.as_posix()}"
    elif _default_db.exists():
        DATABASE_URL = f"sqlite:///{_default_db.as_posix()}"
    elif _legacy_db.exists():
        DATABASE_URL = f"sqlite:///{_legacy_db.as_posix()}"
    else:
        DATABASE_URL = f"sqlite:///{_default_db.as_posix()}"

JWT_SECRET = os.getenv("JWT_SECRET") or os.getenv("MENDALY_JWT_SECRET")
if not JWT_SECRET:
    if IS_PRODUCTION:
        raise RuntimeError(
            "JWT_SECRET environment variable is required when ENV=production. "
            "Set JWT_SECRET to a long random string before starting the server."
        )
    JWT_SECRET = secrets.token_hex(32)
    logger.warning(
        "JWT_SECRET not set — generated an ephemeral development secret. "
        "Tokens will be invalidated on restart. Set JWT_SECRET in .env for stable tokens."
    )

JWT_ALGORITHM = "HS256"
JWT_EXPIRE_MINUTES = int(os.getenv("JWT_EXPIRE_MINUTES", "60"))


def _parse_cors(raw: str) -> list[str]:
    return [origin.strip() for origin in raw.split(",") if origin.strip()]


_cors_raw = os.getenv("CORS_ORIGINS", "").strip()
CORS_ORIGINS = _parse_cors(_cors_raw) if _cors_raw else ([] if IS_PRODUCTION else ["*"])

HEALTH_TIMEOUT = float(os.getenv("HEALTH_TIMEOUT", "2"))

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen3:4b")  # env override; default qwen3:4b
OLLAMA_TIMEOUT = float(os.getenv("OLLAMA_TIMEOUT", "90"))

MEM0_LLM_MODEL = os.getenv("MEM0_LLM_MODEL", OLLAMA_MODEL)
MEM0_EMBEDDER_MODEL = os.getenv("MEM0_EMBEDDER_MODEL", "nomic-embed-text")
# CHROMA_PATH/MEM0_HISTORY_PATH configured above via env+defaults

STT_MODEL = os.getenv("STT_MODEL", "small")
STT_DEVICE = os.getenv("STT_DEVICE", "cpu")  # CPU by design — does not compete with Ollama
STT_COMPUTE_TYPE = os.getenv("STT_COMPUTE_TYPE", "int8")
STT_LANGUAGE = os.getenv("STT_LANGUAGE", "").strip() or None  # empty = auto-detect (hi/en/Hinglish)

FFMPEG_PATH = os.getenv("FFMPEG_PATH", "ffmpeg")
FFPROBE_PATH = os.getenv("FFPROBE_PATH", "ffprobe")

UPLOAD_MAX_BYTES = int(os.getenv("UPLOAD_MAX_BYTES", str(25 * 1024 * 1024)))
UPLOAD_MAX_DURATION_SECONDS = float(os.getenv("UPLOAD_MAX_DURATION_SECONDS", "600"))
ALLOWED_UPLOAD_EXTENSIONS = tuple(
    ext.strip().lower()
    # audio (STT path) + plain-text notes/chat exports (extraction path, no STT)
    for ext in os.getenv("ALLOWED_UPLOAD_EXTENSIONS", "wav,mp3,m4a,ogg,webm,txt,md").split(",")
    if ext.strip()
)
AUDIO_EXTENSIONS = ("wav", "mp3", "m4a", "ogg", "webm")

INGEST_CHUNK_CHARS = int(os.getenv("INGEST_CHUNK_CHARS", "2000"))
INGEST_MAX_CHUNKS = int(os.getenv("INGEST_MAX_CHUNKS", "12"))
INGEST_CANDIDATES_PER_CHUNK = int(os.getenv("INGEST_CANDIDATES_PER_CHUNK", "5"))

CHAT_MAX_MESSAGE_CHARS = int(os.getenv("CHAT_MAX_MESSAGE_CHARS", "2000"))

# Text-to-speech: runs on a separate GPU service, never inside this process on the dev laptop
TTS_BACKEND = os.getenv("TTS_BACKEND", "stub").strip().lower()  # stub | remote | disabled
TTS_SERVICE_URL = os.getenv("TTS_SERVICE_URL", "http://127.0.0.1:8100").rstrip("/")
TTS_SERVICE_TOKEN = os.getenv("TTS_SERVICE_TOKEN", "")
TTS_TIMEOUT = float(os.getenv("TTS_TIMEOUT", "60"))

# Storage backend for uploads and generated audio (Azure Blob can replace LocalDiskStorage later)
STORAGE_BACKEND = os.getenv("STORAGE_BACKEND", "local").strip().lower()  # local | azure
AZURE_STORAGE_CONNECTION_STRING = os.getenv("AZURE_STORAGE_CONNECTION_STRING", "")
AZURE_STORAGE_CONTAINER = os.getenv("AZURE_STORAGE_CONTAINER", "mendaly").strip() or "mendaly"

# Backup / reconciliation
BACKUP_DIR = Path(os.getenv("BACKUP_DIR", ROOT_DIR / "backups"))
BACKUP_DIR.mkdir(parents=True, exist_ok=True)

# --- Production startup guards (ENV=production only) -------------------------
# DEV_AUTH_BYPASS no longer exists in this codebase; the guard is kept so a
# stray env var from an old deployment can never silently weaken auth.
DEV_AUTH_BYPASS = os.getenv("DEV_AUTH_BYPASS", "false").strip().lower() in ("1", "true", "yes", "on")
if IS_PRODUCTION:
    _problems = []
    if DEV_AUTH_BYPASS:
        _problems.append("DEV_AUTH_BYPASS is set/truthy (remove it — auth cannot be bypassed in production)")
    if TTS_BACKEND == "remote" and not TTS_SERVICE_TOKEN:
        _problems.append("TTS_BACKEND=remote but TTS_SERVICE_TOKEN is missing (set it, e.g. openssl rand -hex 32)")
    if not CORS_ORIGINS or "*" in CORS_ORIGINS:
        _problems.append("CORS_ORIGINS must list explicit origins in production (no wildcard)")
    if _problems:
        raise RuntimeError(
            "ENV=production refused to start: " + "; ".join(_problems) + ". Fix these env vars (see DEPLOY.md)."
        )
