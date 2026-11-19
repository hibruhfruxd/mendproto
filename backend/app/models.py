import uuid
from datetime import datetime, timezone

from sqlalchemy import JSON, Boolean, DateTime, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


def new_id(prefix: str) -> str:
    return f"{prefix}_{uuid.uuid4().hex[:16]}"


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "users"

    user_id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: new_id("usr"))
    email: Mapped[str] = mapped_column(String, unique=True, index=True)
    full_name: Mapped[str] = mapped_column(String)
    password_hash: Mapped[str] = mapped_column(String)
    ethics_policy_accepted: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    personas: Mapped[list["Persona"]] = relationship(back_populates="user", cascade="all, delete-orphan")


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
    avatar_initial: Mapped[str] = mapped_column(String)
    is_voice_enabled: Mapped[bool] = mapped_column(Boolean, default=False)
    consent_verified: Mapped[bool] = mapped_column(Boolean, default=False)
    last_talked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    user: Mapped[User] = relationship(back_populates="personas")
    memories: Mapped[list["EnhancedTextMemory"]] = relationship(back_populates="persona", cascade="all, delete-orphan")
    messages: Mapped[list["MendlyMessage"]] = relationship(back_populates="persona", cascade="all, delete-orphan")
    profile: Mapped["PersonaSynthesizedProfile | None"] = relationship(back_populates="persona", cascade="all, delete-orphan")
    uploads: Mapped[list["RawMemoryUpload"]] = relationship(cascade="all, delete-orphan")
    sessions: Mapped[list["MendlySession"]] = relationship(cascade="all, delete-orphan")
    consent_logs: Mapped[list["PersonaConsentLog"]] = relationship(cascade="all, delete-orphan")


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
    persona_id: Mapped[str] = mapped_column(ForeignKey("personas.persona_id", ondelete="CASCADE"), index=True)
    upload_id: Mapped[str | None] = mapped_column(ForeignKey("raw_memory_uploads.upload_id", ondelete="SET NULL"), nullable=True)
    source_type: Mapped[str] = mapped_column(String)
    context_prompt: Mapped[str | None] = mapped_column(Text, nullable=True)
    persona_response: Mapped[str | None] = mapped_column(Text, nullable=True)
    approved_for_llm_training: Mapped[bool] = mapped_column(Boolean, default=False)
    original_timestamp: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    approved_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    persona: Mapped[Persona] = relationship(back_populates="memories")


class MendlySession(Base):
    __tablename__ = "mendly_sessions"

    session_id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: new_id("ses"))
    persona_id: Mapped[str] = mapped_column(ForeignKey("personas.persona_id", ondelete="CASCADE"), index=True)
    user_id: Mapped[str] = mapped_column(ForeignKey("users.user_id", ondelete="CASCADE"))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class MendlyMessage(Base):
    __tablename__ = "mendly_messages"

    message_id: Mapped[str] = mapped_column(String, primary_key=True, default=lambda: new_id("msg"))
    persona_id: Mapped[str] = mapped_column(ForeignKey("personas.persona_id", ondelete="CASCADE"), index=True)
    session_id: Mapped[str] = mapped_column(ForeignKey("mendly_sessions.session_id", ondelete="CASCADE"))
    sender: Mapped[str] = mapped_column(String)
    message_text: Mapped[str] = mapped_column(Text)
    voice_requested: Mapped[bool] = mapped_column(Boolean, default=False)
    voice_status: Mapped[str | None] = mapped_column(String, nullable=True)  # processing | ready | failed | unavailable
    voice_audio_key: Mapped[str | None] = mapped_column(String, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    persona: Mapped[Persona] = relationship(back_populates="messages")
