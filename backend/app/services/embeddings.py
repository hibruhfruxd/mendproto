"""Text embeddings with a local Ollama model."""

import ollama

from .. import config


def embed(texts: list[str]) -> list[list[float]]:
    if not texts:
        return []
    client = ollama.Client(host=config.OLLAMA_BASE_URL, timeout=config.OLLAMA_TIMEOUT)
    model = getattr(config, "EMBEDDING_MODEL", "bge-m3")
    return [list(v) for v in client.embed(model=model, input=texts).embeddings]
EMBEDDING_MODEL = "bge-m3"

def cosine(a: list[float], b: list[float]) -> float:
    dot = sum(x * y for x, y in zip(a, b))
    na = sum(x * x for x in a) ** 0.5
    nb = sum(y * y for y in b) ** 0.5
    return dot / (na * nb) if na and nb else 0.0