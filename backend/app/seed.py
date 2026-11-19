from datetime import datetime, timedelta, timezone

from sqlalchemy.orm import Session

from .database import SessionLocal
from .models import (
    ConsentSetting,
    EnhancedTextMemory,
    MendlyMessage,
    MendlySession,
    Persona,
    PersonaConsentLog,
    PersonaSynthesizedProfile,
    PrivacySetting,
    User,
)
from .security import hash_password

TEST_EMAIL = "test@mendaly.dev"
TEST_PASSWORD = "test123"


def seed_if_empty() -> bool:
    db: Session = SessionLocal()
    try:
        if db.query(User).first():
            return False

        user = User(
            email=TEST_EMAIL,
            full_name="Test User",
            password_hash=hash_password(TEST_PASSWORD),
            ethics_policy_accepted=True,
        )
        db.add(user)
        db.flush()

        db.add(ConsentSetting(user_id=user.user_id, store_memories=True, voice=True, persona_sharing=False, improve=False))
        db.add(PrivacySetting(user_id=user.user_id, settings={"autoDelete": "2 years"}))

        persona = Persona(
            user_id=user.user_id,
            display_name="Ammi",
            relationship_label="mother",
            avatar_initial="A",
            is_voice_enabled=False,
            consent_verified=True,
            last_talked_at=datetime.now(timezone.utc) - timedelta(days=2),
        )
        db.add(persona)
        db.flush()

        db.add(PersonaConsentLog(
            persona_id=persona.persona_id,
            user_id=user.user_id,
            owns_data_rights=True,
            acknowledges_ai_not_real_person=True,
        ))

        db.add(PersonaSynthesizedProfile(
            persona_id=persona.persona_id,
            core_system_prompt="You are Ammi, the user's mother. Speak in character.",
            speaking_style_summary="tone=Warm; formality=medium; humour=gentle",
            tone="Warm",
            formality="medium",
            humour="gentle",
            memory_depth="deep",
            emotional_traits=["caring", "nostalgic"],
            language_mix=["english", "urdu"],
            avoid_topics=["politics"],
            time_limit_min=30,
        ))

        now = datetime.now(timezone.utc)
        seed_memories = [
            ("chat_export", "Sunday call about the garden", "She asked about my tomatoes and laughed about the neighbour's cat."),
            ("letter_note", "Diary from 1998", "She wrote about making biryani for my birthday and how I never finish it."),
            ("voice_note", "Voice note from monsoon evening", "A recording of her singing a ghazal while making chai."),
        ]
        for source_type, title, body in seed_memories:
            db.add(EnhancedTextMemory(
                persona_id=persona.persona_id,
                source_type=source_type,
                context_prompt=title,
                persona_response=body,
                approved_for_llm_training=True,
                approved_at=now,
            ))

        session = MendlySession(persona_id=persona.persona_id, user_id=user.user_id)
        db.add(session)
        db.flush()
        db.add(MendlyMessage(persona_id=persona.persona_id, session_id=session.session_id, sender="persona_ai", message_text="Beta, you came. Sit, I made chai."))

        db.commit()
        return True
    finally:
        db.close()
