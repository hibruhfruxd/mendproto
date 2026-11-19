import logging
import os
import secrets
from pathlib import Path

logger = logging.getLogger("mendaly.config")

BASE_DIR = Path(__file__).resolve().parent.parent

ENV = os.getenv("ENV", "development").strip().lower()
IS_PRODUCTION = ENV == "production"

DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{BASE_DIR / 'mendaly.db'}")
UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", BASE_DIR / "storage" / "uploads"))
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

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

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen3:4b")  # env override; default qwen3:4b
OLLAMA_TIMEOUT = float(os.getenv("OLLAMA_TIMEOUT", "90"))

MEM0_LLM_MODEL = os.getenv("MEM0_LLM_MODEL", OLLAMA_MODEL)
MEM0_EMBEDDER_MODEL = os.getenv("MEM0_EMBEDDER_MODEL", "nomic-embed-text")
CHROMA_PATH = Path(os.getenv("CHROMA_PATH", BASE_DIR / "storage" / "chroma"))
MEM0_HISTORY_PATH = Path(os.getenv("MEM0_HISTORY_PATH", BASE_DIR / "storage" / "mem0_history.db"))
