"""Optional integration test against a real local Ollama.

Skipped by default. To run with qwen3:4b and nomic-embed-text:

    ollama pull qwen3:4b
    ollama pull nomic-embed-text
    set MENDALY_RUN_OLLAMA_TESTS=1
    python -m pytest tests/test_ollama_integration.py -v
"""

import os
import uuid

import pytest

pytestmark = pytest.mark.skipif(
    os.getenv("MENDALY_RUN_OLLAMA_TESTS") != "1",
    reason="Set MENDALY_RUN_OLLAMA_TESTS=1 to run against a real local Ollama",
)


def test_real_llm_roundtrip():
    from app.services import llm

    reply = llm.generate(
        "You are Ammi, the user's mother. Be warm and brief.",
        [{"title": "Diary 1998", "text": "She makes biryani for the user's birthday."}],
        [],
        "Do you remember my birthday cake?",
    )
    assert isinstance(reply, str) and reply.strip()


def test_real_mem0_add_search():
    from app.services import memory

    persona_id = f"per_test_{uuid.uuid4().hex[:8]}"
    assert memory.add(persona_id, "The user loves biryani and grows tomatoes in the garden.") is True
    results = memory.search(persona_id, "biryani", limit=5)
    assert isinstance(results, list)
