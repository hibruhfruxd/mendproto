import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

DATABASE_URL = os.getenv("DATABASE_URL", f"sqlite:///{BASE_DIR / 'mendaly.db'}")
UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", BASE_DIR / "storage" / "uploads"))
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

JSON_STORE_PATH = Path(os.getenv("JSON_STORE_PATH", BASE_DIR / "storage" / "data.json"))
DEV_AUTH_BYPASS = os.getenv("DEV_AUTH_BYPASS", "true").lower() in {"1", "true", "yes", "on"}

OLLAMA_BASE_URL = os.getenv("OLLAMA_BASE_URL", "http://127.0.0.1:11434").rstrip("/")
OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "")  # empty = first installed model
OLLAMA_TIMEOUT = float(os.getenv("OLLAMA_TIMEOUT", "90"))
