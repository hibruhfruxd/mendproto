import pytest

from app.services import stt


def test_transcribe_normalizes_output(monkeypatch):
    class FakeInfo:
        language = "hi"

    class FakeSegment:
        def __init__(self, text, start, end):
            self.text = text
            self.start = start
            self.end = end

    class FakeModel:
        def transcribe(self, path, language=None, beam_size=None):
            assert language is None or language == "hi"
            segments = iter([FakeSegment(" haan bhai ", 0.0, 1.0), FakeSegment("", 1.0, 2.0), FakeSegment("kaise ho", 2.0, 3.0)])
            return segments, FakeInfo()

    monkeypatch.setattr(stt, "_get_model", lambda: FakeModel())
    stt.reset_model_for_tests()
    out = stt.transcribe("fake.wav")
    assert out["text"] == "haan bhai kaise ho"
    assert out["language"] == "hi"
    assert out["segments"][0]["start"] == 0.0


def test_transcribe_language_override(monkeypatch):
    seen = {}

    class FakeInfo:
        language = "en"

    class FakeModel:
        def transcribe(self, path, language=None, beam_size=None):
            seen["language"] = language
            return iter([]), FakeInfo()

    monkeypatch.setattr(stt, "_get_model", lambda: FakeModel())
    monkeypatch.setattr("app.services.ingest.stt", stt)
    stt.reset_model_for_tests()
    stt.transcribe("fake.wav", language="hi")
    assert seen["language"] == "hi"


def test_convert_fails_clearly_without_ffmpeg(monkeypatch):
    monkeypatch.setattr(stt.shutil, "which", lambda name: None)
    with pytest.raises(RuntimeError, match="ffmpeg"):
        stt.convert_to_wav16k("in.wav", "out.wav")


def test_convert_reports_ffmpeg_failure(monkeypatch):
    class FakeProc:
        returncode = 1
        stderr = b"broken pipe"

    monkeypatch.setattr(stt, "ffmpeg_available", lambda: True)
    monkeypatch.setattr(stt.subprocess, "run", lambda *a, **kw: FakeProc())
    with pytest.raises(RuntimeError, match="conversion failed"):
        stt.convert_to_wav16k("in.wav", "out.wav")
