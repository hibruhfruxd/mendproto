from datetime import datetime, timezone


def iso(dt: datetime | None) -> str | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.isoformat().replace("+00:00", "Z")


def persona_out(p) -> dict:
    return {
        "persona_id": p.persona_id,
        "user_id": p.user_id,
        "display_name": p.display_name,
        "relationship_label": p.relationship_label,
        "avatar_initial": p.avatar_initial,
        "is_voice_enabled": p.is_voice_enabled,
        "consent_verified": p.consent_verified,
        "last_talked_at": iso(p.last_talked_at),
        "created_at": iso(p.created_at),
    }


def memory_out(m) -> dict:
    return {
        "memory_id": m.memory_id,
        "persona_id": m.persona_id,
        "source_type": m.source_type,
        "persona_response": m.persona_response,
        "title": m.context_prompt,
        "created_at": iso(m.original_timestamp),
        "approved_at": iso(m.approved_at),
    }


def message_out(m) -> dict:
    return {
        "id": m.message_id,
        "persona_id": m.persona_id,
        "sender": m.sender,
        "text": m.message_text,
        "created_at": iso(m.created_at),
    }
