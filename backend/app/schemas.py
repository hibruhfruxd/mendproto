from typing import Any

from pydantic import BaseModel, Field


class SignUpRequest(BaseModel):
    fullName: str = Field(min_length=1)
    email: str = Field(min_length=3)
    password: str = Field(min_length=6)


class LogInRequest(BaseModel):
    email: str
    password: str


class ConsentPrefs(BaseModel):
    storeMemories: bool = True
    voice: bool = False
    personaSharing: bool = False
    improve: bool = False


class PersonaDraft(BaseModel):
    name: str = Field(min_length=1)
    relationship: str = "friend"
    tone: str | None = None
    formality: str | int | None = None
    humour: str | int | None = None
    memoryDepth: str | int | None = None
    avoidTopics: list[str] = []
    timeLimitMin: int | None = None


class PersonaConsent(BaseModel):
    owns_data_rights: bool = False
    acknowledges_ai_not_real_person: bool = False


class CreatePersonaRequest(BaseModel):
    draft: PersonaDraft
    consent: PersonaConsent = PersonaConsent()


class MemoryItem(BaseModel):
    memory_id: str | None = None
    title: str | None = None
    source_type: str = "letter_note"
    persona_response: str | None = None
    created_at: str | None = None


class ApproveMemoriesRequest(BaseModel):
    items: list[MemoryItem]
    options: dict[str, Any] = {}


class ChatRequest(BaseModel):
    text: str = Field(min_length=1)
    voice: bool = False


class VoiceToggleRequest(BaseModel):
    enabled: bool


class PrivacyPrefs(BaseModel):
    settings: dict[str, Any] = {}
