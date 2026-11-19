import json
import logging
import time
import urllib.request
from typing import Any, Dict, Iterator, List, Optional

from .. import config

logger = logging.getLogger("mendaly.llm")

_MEMORY_HEADER = (
    "Shared memories for context — reference them naturally, never list them:"
)


class LLMUnavailableError(RuntimeError):
    pass


def _format_memories(memories: Optional[List[Dict[str, Any]]]) -> List[str]:
    lines: List[str] = []
    for mem in memories or []:
        if not isinstance(mem, dict):
            continue
        text = (mem.get("text") or mem.get("memory") or "").strip()
        title = (mem.get("title") or "").strip()
        body = text or title
        if not body:
            continue
        lines.append(f"- {title}: {body[:300]}" if title and text else f"- {body[:300]}")
    return lines


def build_messages(
    system_prompt: str,
    memories: Optional[List[Dict[str, Any]]],
    history: Optional[List[Dict[str, Any]]],
    user_message: str,
) -> List[Dict[str, str]]:
    prompt = system_prompt
    mem_lines = _format_memories(memories)
    if mem_lines:
        prompt = "\n".join([prompt, _MEMORY_HEADER, *mem_lines])
    messages: List[Dict[str, str]] = [{"role": "system", "content": prompt}]
    for item in history or []:
        if not isinstance(item, dict):
            continue
        role = item.get("role")
        content = (item.get("content") or "").strip()
        if role in {"user", "assistant"} and content:
            messages.append({"role": role, "content": content})
    messages.append({"role": "user", "content": user_message})
    return messages


def _ollama_request(path: str, payload: Dict[str, Any]) -> urllib.request.Request:
    url = f"{config.OLLAMA_BASE_URL}{path}"
    data = json.dumps(payload).encode("utf-8")
    return urllib.request.Request(
        url, data=data, headers={"Content-Type": "application/json"}, method="POST"
    )


def _ollama_json(path: str, payload: Dict[str, Any]) -> Dict[str, Any]:
    req = _ollama_request(path, payload)
    start = time.monotonic()
    with urllib.request.urlopen(req, timeout=config.OLLAMA_TIMEOUT) as res:
        result = json.loads(res.read().decode("utf-8"))
    logger.info("ollama %s ok in %.0fms (model=%s)", path, (time.monotonic() - start) * 1000, config.OLLAMA_MODEL)
    return result


def _base_payload(messages: List[Dict[str, str]], stream: bool) -> Dict[str, Any]:
    return {
        "model": config.OLLAMA_MODEL,
        "messages": messages,
        "stream": stream,
        "options": {"temperature": 0.8},
    }


def generate(
    system_prompt: str,
    memories: Optional[List[Dict[str, Any]]],
    history: Optional[List[Dict[str, Any]]],
    user_message: str,
) -> str:
    messages = build_messages(system_prompt, memories, history, user_message)
    payload = _base_payload(messages, stream=False)
    try:
        result = _ollama_json("/api/chat", payload)
    except Exception as exc:
        logger.warning(
            "Ollama unreachable or request failed (model=%s url=%s): %s",
            config.OLLAMA_MODEL, config.OLLAMA_BASE_URL, exc,
        )
        raise LLMUnavailableError(str(exc)) from exc
    reply = (result.get("message") or {}).get("content", "").strip()
    if not reply:
        logger.warning("Ollama returned an empty reply (model=%s)", config.OLLAMA_MODEL)
        raise LLMUnavailableError("Ollama returned an empty reply")
    return reply


def generate_stream(
    system_prompt: str,
    memories: Optional[List[Dict[str, Any]]],
    history: Optional[List[Dict[str, Any]]],
    user_message: str,
) -> Iterator[str]:
    """Optional streaming variant. Yields content chunks as they arrive.

    Not wired into the default request path; callers that want streaming
    should consume this iterator and handle LLMUnavailableError themselves.
    """
    messages = build_messages(system_prompt, memories, history, user_message)
    payload = _base_payload(messages, stream=True)
    req = _ollama_request("/api/chat", payload)
    try:
        with urllib.request.urlopen(req, timeout=config.OLLAMA_TIMEOUT) as res:
            for raw in res:
                line = raw.decode("utf-8").strip() if isinstance(raw, bytes) else str(raw).strip()
                if not line:
                    continue
                try:
                    chunk = json.loads(line)
                except json.JSONDecodeError:
                    continue
                piece = (chunk.get("message") or {}).get("content", "")
                if piece:
                    yield piece
    except Exception as exc:
        logger.warning(
            "Ollama streaming failed (model=%s url=%s): %s",
            config.OLLAMA_MODEL, config.OLLAMA_BASE_URL, exc,
        )
        raise LLMUnavailableError(str(exc)) from exc
