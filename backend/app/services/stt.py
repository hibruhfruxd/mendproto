"""Speech-to-text service placeholders and audio utilities.

TODO(new-model): wire faster-whisper back in for transcription. The model
name is configurable through STT_MODEL. The ffmpeg/ffprobe helpers below are
not model-specific and remain usable by the upload pipeline.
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
    """Load the configured STT model.

    TODO(new-model): implement faster-whisper model loading with STT_MODEL.
    """
    raise NotImplementedError("TODO(new-model)")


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
    """Transcribe audio with faster-whisper.

    TODO(new-model): implement transcription with the configured STT_MODEL.
    """
    raise NotImplementedError("TODO(new-model)")
