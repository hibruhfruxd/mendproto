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
#   mock          — return a generated tone; local dev, tests, and current stub
#   maya2_native  — TODO(new-model): wire the Maya 2 Native engine
TTS_ENGINE = os.getenv("TTS_ENGINE", "mock").strip().lower()

MAX_TEXT_CHARS = int(os.getenv("MAX_TEXT_CHARS", "5000"))
MAX_REFERENCE_BYTES = int(os.getenv("MAX_REFERENCE_BYTES", str(25 * 1024 * 1024)))
