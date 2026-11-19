import json
import re
import urllib.request

from . import config

_STOPWORDS = {
    "the", "a", "an", "and", "or", "is", "are", "was", "were", "to", "of", "in", "on",
    "at", "for", "with", "about", "me", "my", "i", "you", "your", "what", "how", "when",
    "did", "do", "does", "have", "has", "had", "it", "its", "that", "this", "be", "am",
}


def _tokens(text):
    return set(re.findall(r"[a-z0-9']+", (text or "").lower())) - _STOPWORDS


def retrieve_memories(db, persona_id, query_text, limit=4):
    from .models import EnhancedTextMemory

    rows = (
        db.query(EnhancedTextMemory)
        .filter(EnhancedTextMemory.persona_id == persona_id,
                EnhancedTextMemory.approved_for_llm_training.is_(True))
        .order_by(EnhancedTextMemory.approved_at.desc())
        .all()
    )
    if not rows:
        return []

    query_tokens = _tokens(query_text)
    scored = [(len(query_tokens & _tokens(f"{mem.context_prompt or ''} {mem.persona_response or ''}")), mem) for mem in rows]
    keyword_scored = sorted(
        [(score, mem) for score, mem in scored if score > 0],
        key=lambda item: (item[0], item[1].approved_at or item[1].original_timestamp),
        reverse=True,
    )
    if keyword_scored:
        return [mem for _, mem in keyword_scored[:limit]]
    return rows[:limit]


def build_system_prompt(persona, profile, memories):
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
    if memories:
        lines.append("Shared memories for context — reference them naturally, never list them:")
        for mem in memories:
            title = (mem.context_prompt or "memory").strip()
            body = (mem.persona_response or "").strip()
            lines.append(f"- {title}: {body[:300]}")
    lines.append("If you do not know a specific fact about the real person, stay in character and say so rather than inventing it.")
    return "\n".join(lines)


def _ollama_json(path, payload=None, timeout=None):
    url = f"{config.OLLAMA_BASE_URL}{path}"
    headers = {"Content-Type": "application/json"}
    data = json.dumps(payload).encode("utf-8") if payload is not None else None
    req = urllib.request.Request(url, data=data, headers=headers, method="POST" if payload is not None else "GET")
    with urllib.request.urlopen(req, timeout=timeout or config.OLLAMA_TIMEOUT) as res:
        return json.loads(res.read().decode("utf-8"))


def _pick_model():
    if config.OLLAMA_MODEL:
        return config.OLLAMA_MODEL
    try:
        tags = _ollama_json("/api/tags", timeout=5)
    except Exception:
        return None
    models = tags.get("models") or []
    return models[0]["name"] if models else None


def _rule_based_reply(persona, memories):
    name = persona.display_name
    if memories:
        mem = memories[0]
        title = (mem.context_prompt or "").strip()
        body = (mem.persona_response or "").strip()
        if body:
            return f"{name} here. That reminds me of {title or 'something from before'} — {body[:200].rstrip('.')}. It means a lot that you came. (offline reply)"
        return f"{name} here. It reminds me of {title}. It means a lot that you came. (offline reply)"
    return f"{name} here. I hear you. It means a lot that you reached out. (offline reply)"


def generate_reply(db, persona, user_text):
    from .models import MendlyMessage, PersonaSynthesizedProfile

    profile = (
        db.query(PersonaSynthesizedProfile)
        .filter(PersonaSynthesizedProfile.persona_id == persona.persona_id)
        .first()
    )
    memories = retrieve_memories(db, persona.persona_id, user_text)
    system_prompt = build_system_prompt(persona, profile, memories)

    history = (
        db.query(MendlyMessage)
        .filter(MendlyMessage.persona_id == persona.persona_id)
        .order_by(MendlyMessage.created_at.desc())
        .limit(8)
        .all()
    )
    history.reverse()

    messages = [{"role": "system", "content": system_prompt}]
    for msg in history:
        role = "user" if msg.sender == "user" else "assistant"
        messages.append({"role": role, "content": msg.message_text})

    try:
        model = _pick_model()
        if not model:
            return _rule_based_reply(persona, memories)
        payload = {
            "model": model,
            "messages": messages,
            "stream": False,
            "options": {"temperature": 0.8},
        }
        result = _ollama_json("/api/chat", payload)
        reply = (result.get("message") or {}).get("content", "").strip()
        return reply or _rule_based_reply(persona, memories)
    except Exception:
        return _rule_based_reply(persona, memories)
