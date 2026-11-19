"""Standalone MOSS-TTS synthesis service.

Not imported by the Mendaly backend — the backend calls this over HTTP
(see backend/app/services/tts.py). Bearer-token protected:

    curl -X POST http://HOST:8100/synthesize \
      -H "Authorization: Bearer $TOKEN" \
      -F text="hello" \
      -F language=English \
      -F "reference_audio=@ref.wav" \
      --output out.wav
"""

import logging

from fastapi import Depends, FastAPI, File, Form, Header, HTTPException, Response, UploadFile

from . import config
from .engine import VoiceEngine

logger = logging.getLogger("moss_tts.main")
logging.basicConfig(level=logging.INFO)

app = FastAPI(title="Mendaly MOSS-TTS", version="0.1.0")

_engine: VoiceEngine | None = None


def get_engine() -> VoiceEngine:
    global _engine
    if _engine is None:
        _engine = VoiceEngine()
    return _engine


def require_token(authorization: str = Header(default="")) -> None:
    import hmac

    expected = f"Bearer {config.TTS_SERVICE_TOKEN}"
    if not hmac.compare_digest(authorization, expected):
        raise HTTPException(status_code=401, detail="Invalid or missing bearer token")


@app.get("/health")
def health():
    return {"status": "ok", "engine": config.TTS_ENGINE, "model": config.TTS_MODEL_ID if config.TTS_ENGINE == "transformers" else config.OMNI_MODEL}


@app.post("/synthesize", dependencies=[Depends(require_token)])
async def synthesize(
    text: str = Form(...),
    language: str | None = Form(default=None),
    reference_audio: UploadFile = File(...),
):
    text = text.strip()
    if not text:
        raise HTTPException(status_code=400, detail="text must not be empty")
    if len(text) > config.MAX_TEXT_CHARS:
        raise HTTPException(status_code=400, detail=f"text too long ({len(text)} chars); limit is {config.MAX_TEXT_CHARS}")

    suffix = (reference_audio.filename or "ref.wav").rsplit(".", 1)[-1].lower()
    content = await reference_audio.read()
    if len(content) > config.MAX_REFERENCE_BYTES:
        raise HTTPException(status_code=413, detail=f"reference audio too large; limit is {config.MAX_REFERENCE_BYTES} bytes")

    import tempfile
    import os

    fd, ref_path = tempfile.mkstemp(suffix=f".{suffix}")
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(content)
        engine = get_engine()
        audio = engine.synthesize(text=text, reference_audio_path=ref_path, language=language or None)
    except HTTPException:
        raise
    except Exception as exc:
        logger.exception("synthesis failed")
        raise HTTPException(status_code=500, detail=f"synthesis failed: {exc}")
    finally:
        try:
            os.unlink(ref_path)
        except OSError:
            pass

    return Response(content=audio, media_type="audio/wav")
