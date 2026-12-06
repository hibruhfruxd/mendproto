"""Persona-scoped memory: SQLite chunks + bge-m3 embeddings + cosine search."""

import logging
import struct
from datetime import datetime, timezone
import builtins
import logging
import struct
from ..database import SessionLocal
from ..models import MemoryChunk
from . import embeddings

logger = logging.getLogger("mendaly.memory")

SEARCH_THRESHOLD = 0.4
CANDIDATE_K = 12


def _pack(vec: list[float]) -> bytes:
    return struct.pack(f"{len(vec)}f", *vec)


def _unpack(blob: bytes) -> list[float]:
    return builtins.list(struct.unpack(f"{len(blob) // 4}f", blob))

def reset_mem0_for_tests() -> None:
    return None


def _split(text: str, max_chars: int = 1500) -> list[str]:
    text = (text or "").strip()
    if not text:
        return []
    if len(text) <= max_chars:
        return [text]
    return [text[i:i + max_chars] for i in range(0, len(text), max_chars)]


def add(persona_id: str, text, metadata=None, db=None, status: str = "approved") -> bool:
    """Store text as chunks. Accepts a string or a list of {role, content} dicts."""
    if isinstance(text, builtins.list):
        parts = [
            f"{m.get('role', 'user')}: {m.get('content', '')}"
            for m in text
            if m.get("content")
        ]
        text = "\n".join(parts)

    pieces = _split(text)
    if not pieces:
        return False

    own = db is None
    session = db or SessionLocal()
    try:
        persona_user = _user_for_persona(session, persona_id)
        vectors = embeddings.embed(pieces)
        for piece, vec in zip(pieces, vectors):
            session.add(MemoryChunk(
                persona_id=persona_id,
                user_id=persona_user,
                source=(metadata or {}).get("source", "chat"),
                text=piece,
                status=status,
                embedding=_pack(vec),
                embedding_model=embeddings.EMBEDDING_MODEL,
                embedding_dim=len(vec),
                metadata_json=metadata or {},
                created_at=datetime.now(timezone.utc),
            ))
        session.commit()
        return True
    except Exception:
        session.rollback()
        logger.exception("memory.add failed for persona %s", persona_id)
        return False
    finally:
        if own:
            session.close()


def search(persona_id: str, query: str, limit: int = 5, db=None):
    """Return up to `limit` approved chunks for the persona, ranked by cosine."""
    if not query or not query.strip():
        return []

    own = db is None
    session = db or SessionLocal()
    try:
        q_vec = embeddings.embed([query])[0]
        rows = (
            session.query(MemoryChunk)
            .filter(
                MemoryChunk.persona_id == persona_id,
                MemoryChunk.status == "approved",
                MemoryChunk.embedding_model == embeddings.EMBEDDING_MODEL,
            )
            .all()
        )
        scored = []
        for row in rows:
            if not row.embedding:
                continue
            score = embeddings.cosine(q_vec, _unpack(row.embedding))
            scored.append((score, row))
        scored.sort(key=lambda x: x[0], reverse=True)

        results = []
        for score, row in scored[:CANDIDATE_K]:
            if score < SEARCH_THRESHOLD:
                continue
            results.append({
                "memory_id": row.chunk_id,
                "text": row.text,
                "score": round(score, 4),
                "created_at": row.created_at.isoformat() if row.created_at else None,
            })
            if len(results) >= limit:
                break
        return results
    except Exception:
        logger.exception("memory.search failed for persona %s", persona_id)
        return []
    finally:
        if own:
            session.close()


def list(persona_id: str, limit: int = 100, db=None):
    own = db is None
    session = db or SessionLocal()
    try:
        rows = (
            session.query(MemoryChunk)
            .filter(MemoryChunk.persona_id == persona_id)
            .order_by(MemoryChunk.created_at.desc())
            .limit(limit)
            .all()
        )
        return [{"memory_id": r.chunk_id, "text": r.text, "status": r.status} for r in rows]
    finally:
        if own:
            session.close()


def delete(persona_id: str, memory_id: str) -> bool:
    session = SessionLocal()
    try:
        n = (
            session.query(MemoryChunk)
            .filter(MemoryChunk.persona_id == persona_id, MemoryChunk.chunk_id == memory_id)
            .delete()
        )
        session.commit()
        return n > 0
    except Exception:
        session.rollback()
        logger.exception("memory.delete failed")
        return False
    finally:
        session.close()


def _user_for_persona(session, persona_id: str):
    from ..models import Persona
    p = session.query(Persona).filter(Persona.persona_id == persona_id).first()
    return p.user_id if p else None