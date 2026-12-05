from sqlalchemy import create_engine, event
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from .config import DATABASE_URL

connect_args = {"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {}
engine = create_engine(DATABASE_URL, connect_args=connect_args)

if DATABASE_URL.startswith("sqlite"):
    @event.listens_for(engine, "connect")
    def _set_sqlite_pragma(dbapi_connection, connection_record):
        cursor = dbapi_connection.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)


class Base(DeclarativeBase):
    pass


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    from . import models

    Base.metadata.create_all(bind=engine)
    _ensure_sqlite_columns()


def _ensure_sqlite_columns() -> None:
    """Lightweight SQLite additive migration for existing local DBs.
    Alembic is the canonical migration path; this keeps legacy dev DBs usable."""
    if not DATABASE_URL.startswith("sqlite"):
        return
    with engine.begin() as conn:
        def cols(table: str) -> set[str]:
            rows = conn.exec_driver_sql(f"PRAGMA table_info({table})").fetchall()
            return {r[1] for r in rows}
        def add(table: str, col: str, ddl: str):
            if table in {r[0] for r in conn.exec_driver_sql("SELECT name FROM sqlite_master WHERE type='table'").fetchall()} and col not in cols(table):
                conn.exec_driver_sql(f"ALTER TABLE {table} ADD COLUMN {col} {ddl}")

        add("users", "username", "VARCHAR")
        add("users", "updated_at", "DATETIME")
        add("personas", "description", "TEXT")
        add("personas", "personality_configuration", "JSON")
        add("personas", "voice_configuration", "JSON")
        add("personas", "avatar_path", "VARCHAR")
        add("personas", "updated_at", "DATETIME")
        add("enhanced_text_memories", "user_id", "VARCHAR")
        add("enhanced_text_memories", "conversation_id", "VARCHAR")
        add("enhanced_text_memories", "title", "VARCHAR")
        add("enhanced_text_memories", "content", "TEXT")
        add("enhanced_text_memories", "memory_type", "VARCHAR")
        add("enhanced_text_memories", "importance", "INTEGER")
        add("enhanced_text_memories", "metadata", "JSON")
        add("enhanced_text_memories", "created_at", "DATETIME")
        add("enhanced_text_memories", "updated_at", "DATETIME")
        add("mendly_sessions", "conversation_id", "VARCHAR")
        add("mendly_messages", "conversation_id", "VARCHAR")
        add("mendly_messages", "role", "VARCHAR")
        add("mendly_messages", "audio_path", "VARCHAR")
        add("mendly_messages", "metadata", "JSON")
        add("mendly_messages", "voice_requested", "BOOLEAN DEFAULT 0")
        add("mendly_messages", "voice_status", "VARCHAR")
        add("mendly_messages", "voice_audio_key", "VARCHAR")
        add("audio_records", "transcription_error", "TEXT")
        add("audio_records", "transcription_attempts", "INTEGER")
        add("audio_records", "last_transcription_at", "DATETIME")
        add("audio_records", "transcribed_at", "DATETIME")
