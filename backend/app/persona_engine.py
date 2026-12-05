import logging

from . import config
from .services import llm, memory

logger = logging.getLogger("mendaly.persona_engine")


def retrieve_memories(db, persona_id, query_text, limit=5):
    """Kept for backwards compatibility — delegates to the memory service."""
    try:
        from .models import ConsentSetting, Persona
        persona = db.query(Persona).filter(Persona.persona_id == persona_id).first()
        if persona:
            consent = db.query(ConsentSetting).filter(ConsentSetting.user_id == persona.user_id).first()
            if consent is not None and not consent.store_memories:
                return []
    except Exception:
        pass
    return memory.search(persona_id, query_text, limit=limit, db=db)


def build_system_prompt(persona, profile):
    lines = [
        f"You are {persona.display_name}, the user's {persona.relationship_label}.",
        f"You are an AI recreation of {persona.display_name} — not the real person.",
        "Stay in character at all times. If the user asks directly whether you are real, be honest that you are an AI.",
    ]
    if profile:
        if profile.core_system_prompt:
            lines.append(profile.core_system_prompt)
        if profile.speaking_style_summary:
            lines.append(f"Speaking style: {profile.speaking_style_summary}")
        for label, value in (("Tone", profile.tone), ("Formality", profile.formality), ("Humour", profile.humour), ("Memory depth", profile.memory_depth)):
            if value:
                lines.append(f"{label}: {value}")
        if profile.emotional_traits:
            lines.append(f"Emotional traits: {', '.join(profile.emotional_traits)}")
        if profile.language_mix:
            lines.append(f"Languages to mix naturally: {', '.join(profile.language_mix)}")
        if profile.avoid_topics:
            lines.append(f"Avoid these topics completely: {', '.join(profile.avoid_topics)}. Gently steer the conversation elsewhere if they come up.")
    lines.append("Keep replies short (1-4 sentences), warm and conversational, like real chat messages — not essays.")
    lines.append("If you do not know a specific fact about the real person, stay in character and say so rather than inventing it.")
    return "\n".join(lines)


def _rule_based_reply(persona, memories):
    name = persona.display_name
    if memories:
        mem = memories[0]
        title = (mem.get("title") or "").strip() if isinstance(mem, dict) else ""
        body = (mem.get("text") or "").strip() if isinstance(mem, dict) else ""
        if body:
            return f"{name} here. That reminds me of {title or 'something from before'} — {body[:200].rstrip('.')}. It means a lot that you came. (offline reply)"
        return f"{name} here. It reminds me of {title}. It means a lot that you came. (offline reply)"
    return f"{name} here. I hear you. It means a lot that you reached out. (offline reply)"


def generate_reply(db, persona, user_text, history=None):
    from .models import MendlyMessage, PersonaSynthesizedProfile

    profile = (
        db.query(PersonaSynthesizedProfile)
        .filter(PersonaSynthesizedProfile.persona_id == persona.persona_id)
        .first()
    )
    memories = memory.search(persona.persona_id, user_text, limit=5, db=db)
    system_prompt = build_system_prompt(persona, profile)

    if history is None:
        history_rows = (
            db.query(MendlyMessage)
            .filter(MendlyMessage.persona_id == persona.persona_id)
            .order_by(MendlyMessage.created_at.desc())
            .limit(8)
            .all()
        )
        history_rows.reverse()
        history = [
            {"role": "user" if msg.sender == "user" else "assistant", "content": msg.message_text}
            for msg in history_rows
        ]

    try:
        return llm.generate(system_prompt, memories, history, user_text)
    except llm.LLMUnavailableError:
        logger.warning("Using rule-based offline reply for persona %s", persona.persona_id)
        return _rule_based_reply(persona, memories)
