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
    sharing: bool | None = None  # legacy frontend alias
    improve: bool = False

    @property
    def persona_sharing_value(self) -> bool:
        if self.sharing is not None:
            return bool(self.sharing)
        return bool(self.personaSharing)


class PersonaDraft(BaseModel):
    name: str = Field(min_length=1)
    relationship: str = "friend"
    reason: str | None = None
    tone: str | list[str] | None = None
    formality: str | int | float | None = None
    humour: str | int | float | None = None
    memoryDepth: str | int | float | None = None
    phrases: str | list[str] | None = None
    avoidTopics: list[str] = []
    noInventedFacts: bool | None = None
    alwaysLabelAI: bool | None = None
    timeLimit: str | int | None = None
    timeLimitMin: int | None = None

    def normalized_tone(self) -> str | None:
        if self.tone is None:
            return None
        if isinstance(self.tone, list):
            vals = [str(v).strip() for v in self.tone if str(v).strip()]
            return ", ".join(vals) if vals else None
        val = str(self.tone).strip()
        return val or None

    def normalized_phrases(self) -> list[str]:
        if self.phrases is None:
            return []
        if isinstance(self.phrases, list):
            return [str(v).strip() for v in self.phrases if str(v).strip()]
        parts = [p.strip() for p in str(self.phrases).replace("\n", ",").split(",")]
        return [p for p in parts if p]

    def normalized_time_limit_min(self) -> int | None:
        if self.timeLimitMin is not None:
            try:
                return int(self.timeLimitMin)
            except Exception:
                return None
        if self.timeLimit is None:
            return None
        if isinstance(self.timeLimit, int):
            return self.timeLimit
        import re
        m = re.search(r"(\d+)", str(self.timeLimit))
        return int(m.group(1)) if m else None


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
