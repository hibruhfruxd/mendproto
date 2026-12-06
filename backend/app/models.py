import uuid
from datetime import datetime, timezone
from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, Integer, LargeBinary, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:16]}"


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    user_id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: new_id("usr"))
    username: Mapped[str | None] = mapped_column(String, unique=True, index=True, nullable=True)
    email: Mapped[str] = mapped_column(String, unique=True, index=True)
    full_name: Mapped[str] = mapped_column(String)
    password_hash: Mapped[str] = mapped_column(String)
    ethics_policy_accepted: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    personas: Mapped[list["Persona"]] = relationship(back_populates="user", cascade="all, delete-orphan")
    conversations: Mapped[list["Conversation"]] = relationship(back_populates="user", cascade="all, delete-orphan")


class ConsentSetting(Base):
    __tablename__ = "user_consent_settings"

    user_id: Mapped[str] = mapped_column(ForeignKey("users.user_id", ondelete="CASCADE"), primary_key=True)
    store_memories: Mapped[bool] = mapped_column(Boolean, default=True)
    voice: Mapped[bool] = mapped_column(Boolean, default=False)
    persona_sharing: Mapped[bool] = mapped_column(Boolean, default=False)
    improve: Mapped[bool] = mapped_column(Boolean, default=False)


class PrivacySetting(Base):
    __tablename__ = "user_privacy_settings"

    user_id: Mapped[str] = mapped_column(ForeignKey("users.user_id", ondelete="CASCADE"), primary_key=True)
    settings: Mapped[dict] = mapped_column(JSON, default=dict)


class Persona(Base):
    __tablename__ = "personas"

    persona_id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: new_id("per"))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.user_id", ondelete="CASCADE"), index=True)
    display_name: Mapped[str] = mapped_column(String)
    relationship_label: Mapped[str] = mapped_column(String)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    personality_configuration: Mapped[dict] = mapped_column(JSON, default=dict)
    voice_configuration: Mapped[dict] = mapped_column(JSON, default=dict)
    avatar_path: Mapped[str | None] = mapped_column(String, nullable=True)
    avatar_initial: Mapped[str] = mapped_column(String)
    is_voice_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    consent_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    last_talked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    user: Mapped[User] = relationship(back_populates="personas")
    memories: Mapped[list["EnhancedTextMemory"]] = relationship(back_populates="persona", cascade="all, delete-orphan")
    messages: Mapped[list["MendlyMessage"]] = relationship(back_populates="persona", cascade="all, delete-orphan")
    profile: Mapped["PersonaSynthesizedProfile | None"] = relationship(back_populates="persona", cascade="all, delete-orphan")
    uploads: Mapped[list["RawMemoryUpload"]] = relationship(cascade="all, delete-orphan")
    sessions: Mapped[list["MendlySession"]] = relationship(cascade="all, delete-orphan")
    consent_logs: Mapped[list["PersonaConsentLog"]] = relationship(cascade="all, delete-orphan")
    conversations: Mapped[list["Conversation"]] = relationship(back_populates="persona", cascade="all, delete-orphan")
    audio_records: Mapped[list["AudioRecord"]] = relationship(back_populates="persona")


class PersonaConsentLog(Base):
    __tablename__ = "persona_consent_logs"

    log_id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: new_id("pcl"))
    persona_id: Mapped[str] = mapped_column(ForeignKey("personas.persona_id", ondelete="CASCADE"), index=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.user_id", ondelete="CASCADE"))
    owns_data_rights: Mapped[bool] = mapped_column(Boolean, default=False)
    acknowledges_ai_not_real_person: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class PersonaSynthesizedProfile(Base):
    __tablename__ = "persona_synthesized_profiles"

    persona_id: Mapped[str] = mapped_column(ForeignKey("personas.persona_id", ondelete="CASCADE"), primary_key=True)
    core_system_prompt: Mapped[str | None] = mapped_column(Text, nullable=True)
    speaking_style_summary: Mapped[str | None] = mapped_column(Text, nullable=True)
    emotional_traits: Mapped[list] = mapped_column(JSON, default=list)
    language_mix: Mapped[list] = mapped_column(JSON, default=list)
    tone: Mapped[str | None] = mapped_column(String, nullable=True)
    formality: Mapped[str | None] = mapped_column(String, nullable=True)
    humour: Mapped[str | None] = mapped_column(String, nullable=True)
    memory_depth: Mapped[str | None] = mapped_column(String, nullable=True)
    avoid_topics: Mapped[list] = mapped_column(JSON, default=list)
    time_limit_min: Mapped[int | None] = mapped_column(nullable=True)

    persona: Mapped[Persona] = relationship(back_populates="profile")


class RawMemoryUpload(Base):
    __tablename__ = "raw_memory_uploads"

    upload_id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: new_id("upl"))
    persona_id: Mapped[str] = mapped_column(ForeignKey("personas.persona_id", ondelete="CASCADE"), index=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.user_id", ondelete="CASCADE"))
    source_type: Mapped[str] = mapped_column(String)
    original_filename: Mapped[str | None] = mapped_column(String, nullable=True)
    raw_s3_uri: Mapped[str | None] = mapped_column(String, nullable=True)
    file_sha256_hash: Mapped[str | None] = mapped_column(String, nullable=True)
    status: Mapped[str] = mapped_column(String, default="uploaded")
    paused: Mapped[bool] = mapped_column(Boolean, default=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class EnhancedTextMemory(Base):
    __tablename__ = "enhanced_text_memories"

    memory_id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: new_id("mem"))
    user_id: Mapped[str | None] = mapped_column(ForeignKey("users.user_id", ondelete="CASCADE"), index=True, nullable=True)
    persona_id: Mapped[str] = mapped_column(ForeignKey("personas.persona_id", ondelete="CASCADE"), index=True)
    upload_id: Mapped[str | None] = mapped_column(ForeignKey("raw_memory_uploads.upload_id", ondelete="SET NULL"), nullable=True)
    conversation_id: Mapped[str | None] = mapped_column(ForeignKey("conversations.id", ondelete="SET NULL"), index=True, nullable=True)
    title: Mapped[str | None] = mapped_column(String, nullable=True)
    content: Mapped[str | None] = mapped_column(Text, nullable=True)
    memory_type: Mapped[str | None] = mapped_column(String, index=True, nullable=True)
    source_type: Mapped[str] = mapped_column(String)
    importance: Mapped[int | None] = mapped_column(Integer, nullable=True)
    metadata_json: Mapped[dict] = mapped_column("metadata", JSON, default=dict)
    context_prompt: Mapped[str | None] = mapped_column(Text, nullable=True)
    persona_response: Mapped[str | None] = mapped_column(Text, nullable=True)
    approved_for_llm_training: Mapped[bool] = mapped_column(Boolean, default=False)
    original_timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    persona: Mapped[Persona] = relationship(back_populates="memories")
    user: Mapped[User | None] = relationship()


class MendlySession(Base):
    __tablename__ = "mendly_sessions"

    session_id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: new_id("ses"))
    persona_id: Mapped[str] = mapped_column(ForeignKey("personas.persona_id", ondelete="CASCADE"), index=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.user_id", ondelete="CASCADE"))
    conversation_id: Mapped[str | None] = mapped_column(ForeignKey("conversations.id", ondelete="SET NULL"), nullable=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class Conversation(Base):
    __tablename__ = "conversations"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: new_id("conv"))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.user_id", ondelete="CASCADE"), index=True)
    persona_id: Mapped[str | None] = mapped_column(ForeignKey("personas.persona_id", ondelete="CASCADE"), index=True, nullable=True)
    title: Mapped[str | None] = mapped_column(String, nullable=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    ended_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    metadata_json: Mapped[dict] = mapped_column("metadata", JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    user: Mapped[User] = relationship(back_populates="conversations")
    persona: Mapped[Persona | None] = relationship(back_populates="conversations")
    messages: Mapped[list["MendlyMessage"]] = relationship(back_populates="conversation")


class MendlyMessage(Base):
    __tablename__ = "mendly_messages"

    message_id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: new_id("msg"))
    persona_id: Mapped[str] = mapped_column(ForeignKey("personas.persona_id", ondelete="CASCADE"), index=True)
    session_id: Mapped[str] = mapped_column(ForeignKey("mendly_sessions.session_id", ondelete="CASCADE"))
    conversation_id: Mapped[str | None] = mapped_column(ForeignKey("conversations.id", ondelete="SET NULL"), index=True, nullable=True)
    sender: Mapped[str] = mapped_column(String)
    role: Mapped[str | None] = mapped_column(String, nullable=True)
    message_text: Mapped[str] = mapped_column(Text)
    audio_path: Mapped[str | None] = mapped_column(String, nullable=True)
    voice_requested: Mapped[bool] = mapped_column(Boolean, default=False)
    voice_status: Mapped[str | None] = mapped_column(String, nullable=True)  # processing | ready | failed | unavailable
    voice_audio_key: Mapped[str | None] = mapped_column(String, nullable=True)
    metadata_json: Mapped[dict] = mapped_column("metadata", JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    persona: Mapped[Persona] = relationship(back_populates="messages")
    conversation: Mapped[Conversation | None] = relationship(back_populates="messages")


class AudioRecord(Base):
    __tablename__ = "audio_records"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: new_id("aud"))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.user_id", ondelete="CASCADE"), index=True)
    persona_id: Mapped[str | None] = mapped_column(ForeignKey("personas.persona_id", ondelete="SET NULL"), index=True, nullable=True)
    conversation_id: Mapped[str | None] = mapped_column(ForeignKey("conversations.id", ondelete="SET NULL"), index=True, nullable=True)
    upload_id: Mapped[str | None] = mapped_column(ForeignKey("raw_memory_uploads.upload_id", ondelete="SET NULL"), index=True, nullable=True)
    file_path: Mapped[str] = mapped_column(String)
    original_filename: Mapped[str | None] = mapped_column(String, nullable=True)
    stored_filename: Mapped[str | None] = mapped_column(String, nullable=True)
    mime_type: Mapped[str | None] = mapped_column(String, nullable=True)
    file_size: Mapped[int | None] = mapped_column(Integer, nullable=True)
    duration: Mapped[float | None] = mapped_column(nullable=True)
    transcript: Mapped[str | None] = mapped_column(Text, nullable=True)
    transcription_status: Mapped[str] = mapped_column(String, default="uploaded")  # uploaded|queued|processing|completed|failed|empty|skipped
    transcription_error: Mapped[str | None] = mapped_column(Text, nullable=True)
    transcription_attempts: Mapped[int] = mapped_column(Integer, default=0)
    last_transcription_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    transcribed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

    user: Mapped[User] = relationship()
    persona: Mapped[Persona | None] = relationship(back_populates="audio_records")
    conversation: Mapped[Conversation | None] = relationship()


class ConsentRecord(Base):
    __tablename__ = "consent_records"

    id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: new_id("csr"))
    user_id: Mapped[str] = mapped_column(ForeignKey("users.user_id", ondelete="CASCADE"), index=True)
    persona_id: Mapped[str | None] = mapped_column(ForeignKey("personas.persona_id", ondelete="CASCADE"), index=True, nullable=True)
    consent_type: Mapped[str] = mapped_column(String, index=True)
    consent_status: Mapped[str] = mapped_column(String)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow, onupdate=utcnow)

class MemoryChunk(Base):
    __tablename__ = "memory_chunks"

    chunk_id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: new_id("chk"))
    persona_id: Mapped[str] = mapped_column(ForeignKey("personas.persona_id", ondelete="CASCADE"), index=True)
    user_id: Mapped[str | None] = mapped_column(ForeignKey("users.user_id", ondelete="CASCADE"), index=True, nullable=True)
    source: Mapped[str] = mapped_column(String, default="chat")  # chat | upload | manual
    text: Mapped[str] = mapped_column(Text)
    status: Mapped[str] = mapped_column(String, default="approved", index=True)  # candidate | approved | rejected
    embedding: Mapped[bytes | None] = mapped_column(LargeBinary, nullable=True)
    embedding_model: Mapped[str | None] = mapped_column(String, nullable=True)
    embedding_dim: Mapped[int | None] = mapped_column(Integer, nullable=True)
    metadata_json: Mapped[dict] = mapped_column("metadata", JSON, default=dict)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)