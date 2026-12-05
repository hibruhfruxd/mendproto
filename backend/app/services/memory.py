"""Persona-scoped memory service.

Uses Mem0 (open source, self-hosted) with a local Chroma vector store and
Ollama for both Mem0's LLM and its embedder, so no external API key is
required. Every Mem0 call is scoped by persona_id, passed as the Mem0
user_id, so memories never leak between personas.

If Mem0 cannot initialize (Ollama down, import failure, disk issues), the
service degrades to the previous keyword-overlap scoring over approved
SQLite memories; it never raises into the chat path.
"""

import logging
import re
from typing import Any, Dict, List, Optional

from .. import config

logger = logging.getLogger("mendaly.memory")

_mem0 = None
_mem0_failed = False

_STOPWORDS = {
    "the", "a", "an", "and", "or", "is", "are", "was", "were", "to", "of", "in", "on",
    "at", "for", "with", "about", "me", "my", "i", "you", "your", "what", "how", "when",
    "did", "do", "does", "have", "has", "had", "it", "its", "that", "this", "be", "am",
}


def _tokens(text: str) -> set:
    return set(re.findall(r"[a-z0-9']+", (text or "").lower())) - _STOPWORDS


def _get_mem0():
    global _mem0, _mem0_failed
    if _mem0 is not None or _mem0_failed:
        return _mem0
    try:
        chroma_path = config.CHROMA_PATH
        chroma_path.mkdir(parents=True, exist_ok=True)
        from mem0 import Memory

        mem0_config = {
            "vector_store": {
                "provider": "chroma",
                "config": {
                    "collection_name": "mendaly_memories",
                    "path": str(chroma_path),
                },
            },
            "llm": {
                "provider": "ollama",
                "config": {
                    "model": config.MEM0_LLM_MODEL,
                    "ollama_base_url": config.OLLAMA_BASE_URL,
                    "temperature": 0.1,
                    "max_tokens": 2000,
                },
            },
            "embedder": {
                "provider": "ollama",
                "config": {
                    "model": config.MEM0_EMBEDDER_MODEL,
                    "ollama_base_url": config.OLLAMA_BASE_URL,
                    "embedding_dims": 768,
                },
            },
            "history_db_path": str(config.MEM0_HISTORY_PATH),
        }
        _mem0 = Memory.from_config(mem0_config)
        logger.info(
            "Mem0 initialized (llm=%s, embedder=%s, chroma=%s)",
            config.MEM0_LLM_MODEL, config.MEM0_EMBEDDER_MODEL, chroma_path,
        )
    except Exception:
        logger.warning(
            "Mem0 unavailable â€” falling back to keyword memory search over SQLite",
            exc_info=True,
        )
        _mem0_failed = True
        _mem0 = None
    return _mem0


def reset_mem0_for_tests() -> None:
    global _mem0, _mem0_failed
    _mem0 = None
    _mem0_failed = False


def _results(raw: Any) -> List[Dict[str, Any]]:
    if isinstance(raw, dict):
        return raw.get("results") or []
    if isinstance(raw, list):
        return raw
    return []


def _mem0_item(item: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "memory_id": item.get("id"),
        "title": None,
        "text": item.get("memory") or "",
        "score": item.get("score"),
        "source": "mem0",
    }


def _sqlite_fallback_search(db, persona_id: str, query_text: str, limit: int) -> List[Dict[str, Any]]:
    if db is None:
        return []
    from ..models import EnhancedTextMemory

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
    scored = [
        (len(query_tokens & _tokens(f"{mem.context_prompt or ''} {mem.persona_response or ''}")), mem)
        for mem in rows
    ]
    keyword_scored = sorted(
        [(score, mem) for score, mem in scored if score > 0],
        key=lambda item: (item[0], item[1].approved_at or item[1].original_timestamp),
        reverse=True,
    )
    chosen = [mem for _, mem in keyword_scored[:limit]] if keyword_scored else rows[:limit]
    return [
        {
            "memory_id": mem.memory_id,
            "title": mem.context_prompt,
            "text": mem.persona_response or "",
            "score": None,
            "source": "sqlite",
        }
        for mem in chosen
    ]


def add(persona_id: str, text, metadata: Optional[Dict[str, Any]] = None) -> bool:
    """Add an exchange to Mem0 for this persona.

    `text` may be a string or a list of {"role", "content"} messages.
    Returns True on success; logs and returns False when Mem0 is
    unavailable (SQLite rows are left untouched).
    """
    mem0 = _get_mem0()
    if mem0 is None:
        logger.warning("Mem0 unavailable â€” skipping memory add for persona %s", persona_id)
        return False
    try:
        kwargs = {"user_id": persona_id}; 
        if metadata: kwargs["metadata"] = metadata; 
        mem0.add(text, **kwargs)
        return True
    except Exception:
        logger.warning("Mem0 add failed for persona %s", persona_id, exc_info=True)
        return False


def search(persona_id: str, query: str, limit: int = 5, db=None) -> List[Dict[str, Any]]:
    mem0 = _get_mem0()
    if mem0 is not None:
        try:
            raw = mem0.search(query, top_k=limit, filters={"user_id": persona_id})
            items = [_mem0_item(item) for item in _results(raw)]
            if items:
                return items[:limit]
            logger.info("Mem0 returned no memories for persona %s â€” trying SQLite fallback", persona_id)
        except Exception:
            logger.warning("Mem0 search failed for persona %s", persona_id, exc_info=True)
    return _sqlite_fallback_search(db, persona_id, query, limit)


def list(persona_id: str, limit: int = 100, db=None) -> List[Dict[str, Any]]:
    mem0 = _get_mem0()
    if mem0 is not None:
        try:
            raw = mem0.get_all(filters={"user_id": persona_id}, top_k=limit)
            return [_mem0_item(item) for item in _results(raw)]
        except Exception:
            logger.warning("Mem0 list failed for persona %s", persona_id, exc_info=True)
            return []
    if db is None:
        return []
    from ..models import EnhancedTextMemory

    rows = (
        db.query(EnhancedTextMemory)
        .filter(EnhancedTextMemory.persona_id == persona_id,
                EnhancedTextMemory.approved_for_llm_training.is_(True))
        .order_by(EnhancedTextMemory.approved_at.desc())
        .all()
    )
    return [
        {
            "memory_id": mem.memory_id,
            "title": mem.context_prompt,
            "text": mem.persona_response or "",
            "score": None,
            "source": "sqlite",
        }
        for mem in rows
    ]


def delete(persona_id: str, memory_id: str) -> bool:
    mem0 = _get_mem0()
    if mem0 is not None:
        try:
            mem0.delete(memory_id)
            return True
        except Exception:
            logger.warning("Mem0 delete failed for memory %s", memory_id, exc_info=True)
    from ..database import SessionLocal
    from ..models import EnhancedTextMemory

    db = SessionLocal()
    try:
        row = (
            db.query(EnhancedTextMemory)
            .filter(EnhancedTextMemory.memory_id == memory_id,
                    EnhancedTextMemory.persona_id == persona_id)
            .first()
        )
        if not row:
            return False
        db.delete(row)
        db.commit()
        return True
    finally:
        db.close()

