import os
import sys
import tempfile
from pathlib import Path

_TEST_DIR = tempfile.mkdtemp(prefix="mendaly_test_")
os.environ["DATABASE_URL"] = f"sqlite:///{_TEST_DIR}/test.db"
os.environ["UPLOAD_DIR"] = f"{_TEST_DIR}/uploads"
os.environ["JSON_STORE_PATH"] = f"{_TEST_DIR}/data.json"
os.environ["CHROMA_PATH"] = f"{_TEST_DIR}/chroma"
os.environ["MEM0_HISTORY_PATH"] = f"{_TEST_DIR}/mem0_history.db"
os.environ.setdefault("OLLAMA_BASE_URL", "http://127.0.0.1:11434")
os.environ.setdefault("OLLAMA_MODEL", "qwen3:4b")

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def client():
    from app.main import app

    return TestClient(app)


@pytest.fixture()
def db_session():
    from app.database import SessionLocal

    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture()
def user_and_persona(db_session):
    import uuid

    from app.models import Persona, User

    suffix = uuid.uuid4().hex[:8]
    user = User(email=f"user_{suffix}@test.dev", full_name="Test", password_hash="x", ethics_policy_accepted=True)
    db_session.add(user)
    db_session.flush()
    persona = Persona(user_id=user.user_id, display_name="Ammi", relationship_label="mother", avatar_initial="A")
    db_session.add(persona)
    db_session.commit()
    db_session.refresh(user)
    db_session.refresh(persona)
    return user, persona
