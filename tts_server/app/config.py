"""Configuration for the standalone MOSS-TTS synthesis service."""

import logging
import os
import secrets

logger = logging.getLogger("moss_tts.config")

ENV = os.getenv("ENV", "production").strip().lower()
IS_PRODUCTION = ENV == "production"

TTS_SERVICE_TOKEN = os.getenv("TTS_SERVICE_TOKEN", "")
if not TTS_SERVICE_TOKEN:
    if IS_PRODUCTION:
        raise RuntimeError(
            "TTS_SERVICE_TOKEN environment variable is required when ENV=production. "
            "Set TTS_SERVICE_TOKEN to a long random string (openssl rand -hex 32)."
        )
    TTS_SERVICE_TOKEN = secrets.token_hex(32)
    logger.warning(
        "TTS_SERVICE_TOKEN not set — generated an ephemeral development token. "
        "Clients will need the new token after restart."
    )

# Engine selection:
#   transformers  — in-process MOSS-TTS via the official HF quick-start code path (default)
#   omni_proxy    — forward to a vLLM-Omni / SGLang-Omni OpenAI-compatible /v1/audio/speech endpoint
#   mock          — return a generated tone; for local dev and tests only
TTS_ENGINE = os.getenv("TTS_ENGINE", "transformers").strip().lower()

# transformers engine settings
TTS_MODEL_ID = os.getenv("TTS_MODEL_ID", "OpenMOSS-Team/MOSS-TTS-v1.5")
TTS_DEVICE = os.getenv("TTS_DEVICE", "cuda")
TTS_DTYPE = os.getenv("TTS_DTYPE", "bfloat16")

# omni_proxy engine settings (OpenAI-compatible MOSS serving)
OMNI_BASE_URL = os.getenv("OMNI_BASE_URL", "http://127.0.0.1:8091").rstrip("/")
OMNI_MODEL = os.getenv("OMNI_MODEL", "OpenMOSS-Team/MOSS-TTS-Local-Transformer-v1.5")
OMNI_REF_TEXT = os.getenv("OMNI_REF_TEXT", "")  # required by Local-Transformer-v1.5
OMNI_TIMEOUT = float(os.getenv("OMNI_TIMEOUT", "300"))

MAX_TEXT_CHARS = int(os.getenv("MAX_TEXT_CHARS", "5000"))
MAX_REFERENCE_BYTES = int(os.getenv("MAX_REFERENCE_BYTES", str(25 * 1024 * 1024)))
