from datetime import datetime, timezone


def iso(dt: datetime | None) -> str | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.isoformat().replace("+00:00", "Z")


def user_out(u) -> dict:
    return {
        "user_id": u.user_id,
        "email": u.email,
        "full_name": u.full_name,
        "ethics_policy_accepted": u.ethics_policy_accepted,
        "created_at": iso(u.created_at),
    }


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
    audio_key = getattr(m, "voice_audio_key", None)
    persona_id = m.persona_id
    return {
        "id": m.message_id,
        "persona_id": persona_id,
        "sender": m.sender,
        "text": m.message_text,
        "created_at": iso(m.created_at),
        "voice": {
            "requested": bool(getattr(m, "voice_requested", False)),
            "status": getattr(m, "voice_status", None),
            "audio_url": f"/personas/{persona_id}/messages/{m.message_id}/audio" if audio_key else None,
        },
    }
