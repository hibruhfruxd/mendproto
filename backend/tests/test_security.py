"""Auth + ownership hardening tests.

Covers: unauthenticated 401s on every protected route, cross-user access
returning 404 (not 403), and the signup/login/happy-path flow.
"""

import pytest

from conftest import make_headers

PROTECTED_ROUTES = [
    ("PUT", "/users/some-id/consent", {"storeMemories": True}),
    ("PUT", "/users/some-id/privacy", {"autoDelete": "1 year"}),
    ("DELETE", "/users/some-id", None),
    ("POST", "/users/some-id/export", None),
    ("GET", "/users/some-id/personas", None),
    ("POST", "/users/some-id/personas", {"draft": {"name": "Ammi", "relationship": "mother"}, "consent": {}}),
    ("DELETE", "/personas/per_x", None),
    ("GET", "/users/some-id/memories", None),
    ("POST", "/personas/per_x/memories/approve", {"items": []}),
    ("DELETE", "/memories/mem_x", None),
    ("POST", "/personas/per_x/uploads", None),
    ("GET", "/uploads/upl_x/status", None),
    ("POST", "/uploads/upl_x/pause", None),
    ("GET", "/uploads/upl_x/candidates", None),
    ("GET", "/personas/per_x/messages", None),
    ("POST", "/personas/per_x/chat", {"text": "hi"}),
]


@pytest.mark.parametrize("method,path,body", PROTECTED_ROUTES)
def test_unauthenticated_requests_get_401(client, method, path, body):
    kwargs = {"json": body} if body is not None else {}
    res = client.request(method, path, **kwargs)
    assert res.status_code == 401, f"{method} {path} -> {res.status_code}"


def test_signup_login_happy_path(client):
    email = "happy@test.dev"
    res = client.post("/auth/signup", json={"fullName": "Happy Path", "email": email, "password": "pw-123456"})
    assert res.status_code == 200
    body = res.json()
    assert body["access_token"] and body["token_type"] == "bearer"
    assert "password_hash" not in body

    login = client.post("/auth/login", json={"email": email, "password": "pw-123456"})
    assert login.status_code == 200
    token = login.json()["access_token"]
    assert "password_hash" not in login.json()

    headers = {"Authorization": f"Bearer {token}"}
    assert client.get(f"/users/{body['user_id']}/personas", headers=headers).status_code == 200


def test_signup_duplicate_email_409(client):
    client.post("/auth/signup", json={"fullName": "A", "email": "dup@test.dev", "password": "pw-123456"})
    res = client.post("/auth/signup", json={"fullName": "B", "email": "dup@test.dev", "password": "pw-123456"})
    assert res.status_code == 409


def test_login_wrong_password_401(client):
    client.post("/auth/signup", json={"fullName": "C", "email": "wrong@test.dev", "password": "pw-123456"})
    res = client.post("/auth/login", json={"email": "wrong@test.dev", "password": "nope-nope"})
    assert res.status_code == 401


def test_invalid_token_401(client):
    res = client.get("/users/anything/personas", headers={"Authorization": "Bearer garbage"})
    assert res.status_code == 401


@pytest.fixture()
def two_users_and_a_persona(db_session, make_user):
    from app.models import Persona

    user_a = make_user()
    user_b = make_user()
    persona = Persona(user_id=user_a.user_id, display_name="Ammi", relationship_label="mother", avatar_initial="A")
    db_session.add(persona)
    db_session.commit()
    db_session.refresh(persona)
    return user_a, user_b, persona


def test_cross_user_access_returns_404_not_403(client, db_session, two_users_and_a_persona):
    from app.models import EnhancedTextMemory, RawMemoryUpload

    user_a, user_b, persona = two_users_and_a_persona
    headers_b = make_headers(user_b)
    pid = persona.persona_id

    memory = EnhancedTextMemory(persona_id=pid, source_type="letter_note", context_prompt="t", persona_response="r", approved_for_llm_training=True)
    db_session.add(memory)
    db_session.commit()
    db_session.refresh(memory)

    upload = RawMemoryUpload(persona_id=pid, user_id=user_a.user_id, source_type="letter_note", status="uploaded")
    db_session.add(upload)
    db_session.commit()
    db_session.refresh(upload)

    checks = [
        ("GET", f"/users/{user_a.user_id}/personas", None),
        ("GET", f"/users/{user_a.user_id}/memories", None),
        ("PUT", f"/users/{user_a.user_id}/consent", {"storeMemories": True}),
        ("PUT", f"/users/{user_a.user_id}/privacy", {}),
        ("DELETE", f"/users/{user_a.user_id}", None),
        ("POST", f"/users/{user_a.user_id}/export", None),
        ("POST", f"/users/{user_a.user_id}/personas", {"draft": {"name": "X"}, "consent": {}}),
        ("DELETE", f"/personas/{pid}", None),
        ("POST", f"/personas/{pid}/memories/approve", {"items": [{"title": "x"}]}),
        ("DELETE", f"/memories/{memory.memory_id}", None),
        ("POST", f"/personas/{pid}/uploads", None),
        ("GET", f"/uploads/{upload.upload_id}/status", None),
        ("POST", f"/uploads/{upload.upload_id}/pause", None),
        ("GET", f"/uploads/{upload.upload_id}/candidates", None),
        ("GET", f"/personas/{pid}/messages", None),
        ("POST", f"/personas/{pid}/chat", {"text": "hi"}),
    ]
    for method, path, body in checks:
        kwargs = {}
        if body is not None:
            kwargs["json"] = body
        if method == "POST" and path.endswith("/uploads"):
            res = client.post(path, data={"source_type": "letter_note"}, headers=headers_b)
        else:
            res = client.request(method, path, headers=headers_b, **kwargs)
        assert res.status_code == 404, f"{method} {path} -> {res.status_code}"


def test_owner_can_still_use_own_resources(client, two_users_and_a_persona):
    user_a, _, persona = two_users_and_a_persona
    headers_a = make_headers(user_a)
    pid = persona.persona_id

    assert client.get(f"/users/{user_a.user_id}/personas", headers=headers_a).status_code == 200
    assert client.get(f"/users/{user_a.user_id}/memories", headers=headers_a).status_code == 200
    assert client.get(f"/personas/{pid}/messages", headers=headers_a).status_code == 200


def test_responses_never_include_password_hash(client, two_users_and_a_persona):
    user_a, _, persona = two_users_and_a_persona
    headers_a = make_headers(user_a)
    for res in [
        client.get(f"/users/{user_a.user_id}/personas", headers=headers_a),
        client.get(f"/users/{user_a.user_id}/memories", headers=headers_a),
    ]:
        assert "password_hash" not in res.text
