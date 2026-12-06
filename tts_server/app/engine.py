"""Voice engine placeholder.

TODO(new-model): wire the Maya 2 Native engine here.

The `mock` backend returns a short generated tone for tests and local plumbing.
Any other backend raises NotImplementedError until the new engine is wired.
"""

import io
import logging
import math
import struct
import wave
from typing import Optional

from . import config

logger = logging.getLogger("mendaly.tts.engine")


def _tone_wav(seconds: float = 0.8, freq: float = 440.0, rate: int = 24000) -> bytes:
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


class VoiceEngine:
    """Loads once, synthesizes many times. Construct at app startup.

    TODO(new-model): replace the mock path with Maya 2 Native.
    """

    def __init__(self) -> None:
        self.backend = config.TTS_ENGINE
        if self.backend == "mock":
            logger.info("engine=mock — generated tone, not a real voice")
        else:
            logger.info("engine=%s — TODO(new-model): engine not wired yet", self.backend)

    def synthesize(self, text: str, reference_audio_path: str, language: Optional[str] = None) -> bytes:
        """Return WAV audio for the given text.

        TODO(new-model): implement Maya 2 Native synthesis.
        """
        if self.backend == "mock":
            return _tone_wav()
        raise NotImplementedError("TODO(new-model)")
