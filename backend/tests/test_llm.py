import logging

import pytest

from app.services import llm


def test_build_messages_injects_memories_and_history():
    msgs = llm.build_messages(
        "You are Ammi.",
        [{"title": "Diary 1998", "text": "loves biryani"}, {"text": "prefers chai"}],
        [{"role": "user", "content": "hi"}, {"role": "assistant", "content": "beta"}],
        "hello again",
    )
    assert msgs[0]["role"] == "system"
    assert "You are Ammi." in msgs[0]["content"]
    assert "Diary 1998: loves biryani" in msgs[0]["content"]
    assert "prefers chai" in msgs[0]["content"]
    assert msgs[1] == {"role": "user", "content": "hi"}
    assert msgs[2] == {"role": "assistant", "content": "beta"}
    assert msgs[-1] == {"role": "user", "content": "hello again"}


def test_generate_returns_reply(monkeypatch):
    monkeypatch.setattr(
        llm, "_ollama_json",
        lambda path, payload: {"message": {"content": " Sit, I made chai. "}},
    )
    reply = llm.generate("sys", [], [], "hello")
    assert reply == "Sit, I made chai."


def test_generate_uses_configured_model(monkeypatch):
    seen = {}

    def fake_json(path, payload):
        seen["model"] = payload["model"]
        return {"message": {"content": "ok"}}

    monkeypatch.setattr(llm, "_ollama_json", fake_json)
    llm.generate("sys", [], [], "hello")
    assert seen["model"] == llm.config.OLLAMA_MODEL


def test_generate_unreachable_raises_and_logs(monkeypatch, caplog):
    def boom(path, payload):
        raise OSError("connection refused")

    monkeypatch.setattr(llm, "_ollama_json", boom)
    with caplog.at_level(logging.WARNING, logger="mendaly.llm"):
        with pytest.raises(llm.LLMUnavailableError):
            llm.generate("sys", [], [], "hello")
    assert any("Ollama" in record.message for record in caplog.records)


def test_generate_empty_reply_raises(monkeypatch):
    monkeypatch.setattr(llm, "_ollama_json", lambda path, payload: {"message": {"content": "  "}})
    with pytest.raises(llm.LLMUnavailableError):
        llm.generate("sys", [], [], "hello")


class _FakeStreamResponse:
    def __init__(self, lines):
        self._lines = lines

    def __enter__(self):
        return iter(self._lines)

    def __exit__(self, *args):
        return False


def test_generate_stream_yields_chunks(monkeypatch):
    lines = [
        b'{"message": {"content": "Sit, "}, "done": false}\n',
        b'{"message": {"content": "beta."}, "done": true}\n',
    ]
    monkeypatch.setattr(llm.urllib.request, "urlopen", lambda req, timeout: _FakeStreamResponse(lines))
    chunks = list(llm.generate_stream("sys", [], [], "hello"))
    assert chunks == ["Sit, ", "beta."]


def test_generate_stream_failure_raises(monkeypatch):
    def boom(req, timeout):
        raise OSError("nope")

    monkeypatch.setattr(llm.urllib.request, "urlopen", boom)
    with pytest.raises(llm.LLMUnavailableError):
        list(llm.generate_stream("sys", [], [], "hello"))
