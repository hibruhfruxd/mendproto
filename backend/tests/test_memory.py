import uuid
from datetime import datetime, timezone
from unittest.mock import MagicMock

import app.services.memory as memory


def _reset():
    memory.reset_mem0_for_tests()


def test_add_scopes_persona(monkeypatch):
    _reset()
    fake = MagicMock()
    monkeypatch.setattr(memory, "_get_mem0", lambda: fake)
    assert memory.add("per_1", "hello") is True
    fake.add.assert_called_once()
    assert fake.add.call_args.kwargs["user_id"] == "per_1"
    _reset()


def test_search_returns_mem0_results(monkeypatch):
    _reset()
    fake = MagicMock()
    fake.search.return_value = {
        "results": [{"id": "m1", "memory": "likes biryani", "score": 0.9}],
    }
    monkeypatch.setattr(memory, "_get_mem0", lambda: fake)
    results = memory.search("per_1", "biryani", limit=5)
    assert results[0]["memory_id"] == "m1"
    assert results[0]["text"] == "likes biryani"
    assert results[0]["source"] == "mem0"
    assert fake.search.call_args.kwargs["filters"] == {"user_id": "per_1"}
    _reset()


def test_search_empty_mem0_falls_back_to_sqlite(monkeypatch, db_session, user_and_persona):
    _reset()
    from app.models import EnhancedTextMemory

    _, persona = user_and_persona
    db_session.add(EnhancedTextMemory(
        persona_id=persona.persona_id,
        source_type="letter_note",
        context_prompt="biryani day",
        persona_response="She loves biryani",
        approved_for_llm_training=True,
        approved_at=datetime.now(timezone.utc),
    ))
    db_session.commit()

    fake = MagicMock()
    fake.search.return_value = {"results": []}
    monkeypatch.setattr(memory, "_get_mem0", lambda: fake)
    results = memory.search(persona.persona_id, "biryani", limit=5, db=db_session)
    assert results and results[0]["source"] == "sqlite"
    assert results[0]["title"] == "biryani day"
    _reset()


def test_search_mem0_exception_falls_back_to_sqlite(monkeypatch, db_session, user_and_persona):
    _reset()
    from app.models import EnhancedTextMemory

    _, persona = user_and_persona
    db_session.add(EnhancedTextMemory(
        persona_id=persona.persona_id,
        source_type="chat_export",
        context_prompt="garden call",
        persona_response="asked about tomatoes",
        approved_for_llm_training=True,
        approved_at=datetime.now(timezone.utc),
    ))
    db_session.commit()

    fake = MagicMock()
    fake.search.side_effect = RuntimeError("boom")
    monkeypatch.setattr(memory, "_get_mem0", lambda: fake)
    results = memory.search(persona.persona_id, "tomatoes", limit=5, db=db_session)
    assert results and results[0]["source"] == "sqlite"
    _reset()


def test_mem0_init_failure_falls_back(monkeypatch, db_session, user_and_persona):
    _reset()
    monkeypatch.setattr(
        memory,
        "_get_mem0",
        lambda: None,
    )
    results = memory.search(user_and_persona[1].persona_id, "anything", db=db_session)
    assert isinstance(results, list)
    _reset()


def test_list_scopes_persona(monkeypatch):
    _reset()
    fake = MagicMock()
    fake.get_all.return_value = {"results": [{"id": "m9", "memory": "fact"}]}
    monkeypatch.setattr(memory, "_get_mem0", lambda: fake)
    results = memory.list("per_9")
    assert results[0]["memory_id"] == "m9"
    assert fake.get_all.call_args.kwargs["filters"] == {"user_id": "per_9"}
    _reset()


def test_delete_mem0(monkeypatch):
    _reset()
    fake = MagicMock()
    monkeypatch.setattr(memory, "_get_mem0", lambda: fake)
    assert memory.delete("per_1", "mem_1") is True
    fake.delete.assert_called_once_with("mem_1")
    _reset()


def test_delete_fallback_sqlite_scoped(monkeypatch, db_session, user_and_persona):
    _reset()
    from app.models import EnhancedTextMemory

    _, persona = user_and_persona
    row = EnhancedTextMemory(
        persona_id=persona.persona_id,
        source_type="letter_note",
        context_prompt="t",
        persona_response="r",
        approved_for_llm_training=True,
        approved_at=datetime.now(timezone.utc),
    )
    db_session.add(row)
    db_session.commit()
    monkeypatch.setattr(memory, "_get_mem0", lambda: None)
    assert memory.delete(persona.persona_id, row.memory_id) is True
    assert memory.delete("per_other", row.memory_id) is False
    _reset()


def test_add_when_mem0_unavailable_returns_false(monkeypatch):
    _reset()
    monkeypatch.setattr(memory, "_get_mem0", lambda: None)
    assert memory.add("per_1", "x") is False
    _reset()
