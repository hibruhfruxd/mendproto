"""Speech-to-text service wrapping faster-whisper (CTranslate2).

CPU + int8 by default so STT never competes with Ollama for the GPU.
Hindi, English and Hinglish work via language auto-detect (default);
set STT_LANGUAGE (e.g. "hi", "en") to force one.

The system ffmpeg CLI is required for 16kHz mono conversion (and ffprobe
for duration probing). If ffmpeg is missing, audio jobs fail with a clear
error instead of crashing the server.
"""

import logging
import math
import shutil
import subprocess
from typing import Any, Dict, Optional

from .. import config

logger = logging.getLogger("mendaly.stt")

_model = None


def ffmpeg_available() -> bool:
    return shutil.which(config.FFMPEG_PATH) is not None


def ffprobe_available() -> bool:
    return shutil.which(config.FFPROBE_PATH) is not None


def _get_model():
    global _model
    if _model is None:
        from faster_whisper import WhisperModel

        logger.info(
            "Loading faster-whisper model=%s device=%s compute_type=%s",
            config.STT_MODEL, config.STT_DEVICE, config.STT_COMPUTE_TYPE,
        )
        _model = WhisperModel(
            config.STT_MODEL,
            device=config.STT_DEVICE,
            compute_type=config.STT_COMPUTE_TYPE,
        )
    return _model


def reset_model_for_tests() -> None:
    global _model
    _model = None


def convert_to_wav16k(input_path: str, output_path: str) -> None:
    if not ffmpeg_available():
        raise RuntimeError(
            f"ffmpeg not found (FFMPEG_PATH={config.FFMPEG_PATH!r}). "
            "Install ffmpeg and ensure it is on PATH, or set FFMPEG_PATH."
        )
    proc = subprocess.run(
        [config.FFMPEG_PATH, "-y", "-i", input_path, "-ar", "16000", "-ac", "1", output_path],
        capture_output=True,
        timeout=600,
    )
    if proc.returncode != 0:
        tail = proc.stderr.decode("utf-8", errors="replace")[-500:] if proc.stderr else "no stderr"
        raise RuntimeError(f"ffmpeg conversion failed (exit {proc.returncode}): {tail}")


def wav16k_duration_seconds(wav_path: str) -> Optional[float]:
    """Duration of a 16kHz 16-bit mono WAV derived from file size."""
    try:
        import wave

        with wave.open(wav_path, "rb") as wf:
            frames = wf.getnframes()
            rate = wf.getframerate()
            if rate <= 0:
                return None
            return frames / float(rate)
    except Exception:
        logger.warning("Could not derive WAV duration for %s", wav_path, exc_info=True)
        return None


def probe_duration_seconds(path: str) -> Optional[float]:
    """Duration via ffprobe, or None when ffprobe is unavailable/unparseable."""
    if not ffprobe_available():
        return None
    proc = subprocess.run(
        [config.FFPROBE_PATH, "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", path],
        capture_output=True,
        timeout=60,
    )
    if proc.returncode != 0:
        return None
    try:
        value = float(proc.stdout.decode("utf-8", errors="replace").strip())
        return value if math.isfinite(value) and value >= 0 else None
    except ValueError:
        return None


def transcribe(audio_path: str, language: Optional[str] = None) -> Dict[str, Any]:
    model = _get_model()
    lang = language if language is not None else config.STT_LANGUAGE
    segments_iter, info = model.transcribe(audio_path, language=lang, beam_size=5)
    segments = []
    texts = []
    for seg in segments_iter:
        text = (seg.text or "").strip()
        if not text:
            continue
        segments.append({"start": seg.start, "end": seg.end, "text": text})
        texts.append(text)
    return {
        "text": " ".join(texts).strip(),
        "language": getattr(info, "language", None),
        "segments": segments,
    }
