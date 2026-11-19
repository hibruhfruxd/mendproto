"""Optional integration test: transcribe a real (generated) audio file.

Skipped by default. Downloads the STT_MODEL weights on first run
(set STT_MODEL=tiny to keep the download small):

    set MENDALY_RUN_STT_TESTS=1
    python -m pytest tests/test_stt_integration.py -v
"""

import math
import os
import struct
import wave

import pytest

pytestmark = pytest.mark.skipif(
    os.getenv("MENDALY_RUN_STT_TESTS") != "1",
    reason="Set MENDALY_RUN_STT_TESTS=1 to run against a real faster-whisper model",
)


def _write_sine_wav(path, seconds=1, freq=440.0, rate=16000):
    frames = b"".join(
        struct.pack("<h", int(12000 * math.sin(2 * math.pi * freq * t / rate)))
        for t in range(rate * seconds)
    )
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(rate)
        wf.writeframes(frames)


def test_transcribe_generated_wav(tmp_path):
    from app.services import stt

    wav_path = tmp_path / "tone.wav"
    _write_sine_wav(wav_path)

    out = stt.transcribe(str(wav_path))
    assert isinstance(out, dict)
    assert {"text", "language", "segments"} <= set(out)
    assert isinstance(out["segments"], list)
