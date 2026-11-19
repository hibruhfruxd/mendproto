"""One-off backfill: load existing approved SQLite memories into Mem0.

NOT run automatically — execute manually when you have Ollama running:

    cd backend
    python scripts/backfill_memories.py

Mem0 scopes memories by user_id; we use persona_id so personas stay isolated.
Idempotency: Mem0 does not deduplicate on re-run, so running this twice will
create duplicate memories. Run it once.
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app.config import CHROMA_PATH, MEM0_EMBEDDER_MODEL, MEM0_LLM_MODEL, OLLAMA_BASE_URL, MEM0_HISTORY_PATH
from app.database import SessionLocal
from app.models import EnhancedTextMemory, Persona


def main() -> None:
    from mem0 import Memory

    mem0_config = {
        "vector_store": {
            "provider": "chroma",
            "config": {"collection_name": "mendaly_memories", "path": str(CHROMA_PATH)},
        },
        "llm": {
            "provider": "ollama",
            "config": {
                "model": MEM0_LLM_MODEL,
                "ollama_base_url": OLLAMA_BASE_URL,
                "temperature": 0.1,
                "max_tokens": 2000,
            },
        },
        "embedder": {
            "provider": "ollama",
            "config": {
                "model": MEM0_EMBEDDER_MODEL,
                "ollama_base_url": OLLAMA_BASE_URL,
                "embedding_dims": 768,
            },
        },
        "history_db_path": str(MEM0_HISTORY_PATH),
    }
    mem0 = Memory.from_config(mem0_config)

    db = SessionLocal()
    try:
        rows = (
            db.query(EnhancedTextMemory)
            .filter(EnhancedTextMemory.approved_for_llm_training.is_(True))
            .all()
        )
        print(f"Found {len(rows)} approved SQLite memories to backfill.")
        for row in rows:
            parts = []
            if row.context_prompt:
                parts.append(f"Memory: {row.context_prompt}")
            if row.persona_response:
                parts.append(row.persona_response)
            text = "\n".join(parts).strip()
            if not text:
                continue
            mem0.add(text, user_id=row.persona_id)
            print(f"  backfilled memory {row.memory_id} for persona {row.persona_id}")
        print("Done.")
    finally:
        db.close()


if __name__ == "__main__":
    main()
