from unittest.mock import MagicMock

from fastapi.testclient import TestClient

from app.main import app


def test_chat_endpoint_uses_llm_and_returns_reply(monkeypatch, user_and_persona, auth_headers):
    _, persona = user_and_persona

    from app.routers import chat as chat_module
    from app.services import llm as llm_module

    monkeypatch.setattr(llm_module, "generate", lambda *a, **kw: " Sit, I made chai. ")
    memory_add = MagicMock(return_value=True)
    monkeypatch.setattr(chat_module.memory_service, "add", memory_add)

    client = TestClient(app)
    res = client.post(f"/personas/{persona.persona_id}/chat", json={"text": "hello amma"}, headers=auth_headers)
    assert res.status_code == 200
    body = res.json()
    assert body["reply"] == " Sit, I made chai. "
    assert "message_id" in body
    memory_add.assert_called_once()
    args = memory_add.call_args.args
    assert args[0] == persona.persona_id


def test_chat_llm_failure_falls_back_to_offline_reply(monkeypatch, user_and_persona, auth_headers):
    _, persona = user_and_persona

    from app.services import llm as llm_module

    def boom(*a, **kw):
        raise llm_module.LLMUnavailableError("connection refused")

    monkeypatch.setattr(llm_module, "generate", boom)
    monkeypatch.setattr("app.routers.chat.memory_service.add", MagicMock(return_value=True))

    client = TestClient(app)
    res = client.post(f"/personas/{persona.persona_id}/chat", json={"text": "hello"}, headers=auth_headers)
    assert res.status_code == 200
    assert "offline reply" in res.json()["reply"]
