"""TTS client. Speaks via a separate GPU service — never inside this process.

TTS_BACKEND:
  stub     — short generated tone WAV (default; local dev and tests)
  remote   — POST {TTS_SERVICE_URL}/synthesize (bearer TTS_SERVICE_TOKEN)
  disabled — every call raises TTSUnavailableError

TODO(new-model): wire the Maya 2 Native voice engine into the remote service.
The stub and bearer-auth remote client are intentionally kept for now.
"""

import logging
import math
import time
import struct
import wave
import io

from .. import config

logger = logging.getLogger("mendaly.tts")


class TTSUnavailableError(RuntimeError):
    pass


def _stub_wav(seconds: float = 0.6, freq: float = 440.0, rate: int = 16000) -> bytes:
    """Stub tone used until TODO(new-model) wires Maya 2 Native."""
    frames = b"".join(
        struct.pack("<h", int(8000 * math.sin(2 * math.pi * freq * t / rate)))
        for t in range(int(rate * seconds))
    )
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(rate)
        wf.writeframes(frames)
    return buf.getvalue()


def speak(text: str, reference_audio_path: str, language: str | None = None) -> tuple[bytes, str]:
    backend = config.TTS_BACKEND
    if backend == "stub":
        logger.info("TTS stub backend — returning generated tone")
        return _stub_wav(), "wav"
    if backend == "disabled":
        raise TTSUnavailableError("TTS is disabled (TTS_BACKEND=disabled)")
    if backend == "remote":
        return _speak_remote(text, reference_audio_path, language)
    raise TTSUnavailableError(f"Unknown TTS_BACKEND={backend!r}")


def _speak_remote(text: str, reference_audio_path: str, language: str | None) -> tuple[bytes, str]:
    """Bearer-auth remote TTS call. TODO(new-model): point at Maya 2 Native."""
    if not config.TTS_SERVICE_TOKEN:
        raise TTSUnavailableError("TTS_SERVICE_TOKEN is not set (required for TTS_BACKEND=remote)")
    try:
        import httpx
    except ImportError as exc:
        raise TTSUnavailableError("httpx is required for TTS_BACKEND=remote") from exc

    url = f"{config.TTS_SERVICE_URL}/synthesize"
    start = time.monotonic()
    try:
        with open(reference_audio_path, "rb") as handle:
            files = {"reference_audio": ("reference", handle, "application/octet-stream")}
            data = {"text": text}
            if language:
                data["language"] = language
            resp = httpx.post(
                url,
                data=data,
                files=files,
                headers={"Authorization": f"Bearer {config.TTS_SERVICE_TOKEN}"},
                timeout=config.TTS_TIMEOUT,
            )
        resp.raise_for_status()
    except Exception as exc:
        logger.warning("TTS remote call failed after %.0fms (%s): %s", (time.monotonic() - start) * 1000, url, exc)
        raise TTSUnavailableError(f"TTS service call failed: {exc}") from exc
    logger.info("tts synthesize ok in %.0fms (%s)", (time.monotonic() - start) * 1000, url)

    media = resp.headers.get("content-type", "audio/wav").split(";")[0].strip().lower()
    fmt = media.replace("audio/", "") or "wav"
    return resp.content, fmt
