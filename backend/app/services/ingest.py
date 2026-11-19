"""Real upload processing job.

Replaces the old elapsed-seconds fake pipeline. Stages are recorded on the
RawMemoryUpload row so /uploads/{id}/status reflects reality:

    queued -> transcribing (audio only) -> extracting -> ready
    anything -> failed (with error_message)

Every stage is wrapped; a failure never crashes the server or leaves the
job stuck — status becomes "failed" with the stage name in the message.
"""

import json
import logging
import os
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional

from .. import config
from ..database import SessionLocal
from ..models import EnhancedTextMemory, RawMemoryUpload
from . import llm, stt
from . import storage as storage_module

logger = logging.getLogger("mendaly.ingest")

_EXTRACTION_SYSTEM = (
    "You extract memorable moments from personal archival material "
    "(transcribed voice notes, letters, chat exports). "
    "Read the excerpt and return ONLY a JSON array of candidate memories. "
    "Each item must have exactly two keys: "
    '{"title": "<short label for the memory>", "text": "<1-3 sentence memory, third person>"}. '
    "Rules: at most 5 items; only genuinely meaningful moments (people, events, feelings, rituals); "
    "no invented facts; no duplicates of the same moment; "
    "if the excerpt contains nothing memorable, return []. "
    "Output raw JSON only — no prose, no markdown fences."
)


def chunk_text(text: str, chunk_chars: int) -> List[str]:
    return [text[i:i + chunk_chars] for i in range(0, len(text), chunk_chars)]


def _parse_candidates(raw: str) -> List[Dict[str, str]]:
    start = raw.find("[")
    end = raw.rfind("]")
    if start == -1 or end == -1 or end <= start:
        raise ValueError("LLM did not return a JSON array")
    data = json.loads(raw[start:end + 1])
    if not isinstance(data, list):
        raise ValueError("LLM output is not a JSON array")
    candidates = []
    for item in data:
        if not isinstance(item, dict):
            continue
        title = str(item.get("title") or "").strip()[:200]
        text = str(item.get("text") or "").strip()[:1000]
        if not text:
            continue
        candidates.append({"title": title or None, "text": text})
    return candidates[: config.INGEST_CANDIDATES_PER_CHUNK]


def extract_candidates(transcript: str, source_type: str) -> List[Dict[str, str]]:
    chunks = chunk_text(transcript, config.INGEST_CHUNK_CHARS)[: config.INGEST_MAX_CHUNKS]
    candidates: List[Dict[str, str]] = []
    failures = 0
    for chunk in chunks:
        user_message = f"Source type: {source_type}\n\nExcerpt:\n{chunk}"
        try:
            raw = llm.generate(_EXTRACTION_SYSTEM, [], [], user_message)
            candidates.extend(_parse_candidates(raw))
        except Exception as exc:
            failures += 1
            logger.warning("Extraction failed for a chunk (%s)", exc)
    if chunks and failures == len(chunks):
        raise RuntimeError(
            f"memory extraction failed on all {len(chunks)} chunk(s) "
            "(is Ollama running?)"
        )
    return candidates


def _read_upload_bytes(path: str) -> Optional[bytes]:
    """Return upload bytes from the local filesystem or the storage backend.

    raw_s3_uri holds an absolute local path for LOCAL_BACKEND=local installs
    (and pre-migration rows), or a blob key for STORAGE_BACKEND=azure.
    """
    if os.path.exists(path):
        with open(path, "rb") as handle:
            return handle.read()
    try:
        storage = storage_module.get_storage()
        if storage.exists(path):
            return storage.read(path)
    except Exception:
        logger.warning("upload read failed for %s", path, exc_info=True)
    return None


def _obtain_text(upload: RawMemoryUpload) -> Optional[str]:
    path = upload.raw_s3_uri
    if not path:
        return None
    ext = Path(path).suffix.lower().lstrip(".")
    if ext in config.AUDIO_EXTENSIONS:
        source_path = path if os.path.exists(path) else None
        temp_source = None
        temp_wav = None
        try:
            if source_path is None:
                data = _read_upload_bytes(path)
                if data is None:
                    return None
                with tempfile.NamedTemporaryFile(suffix=f".{ext or 'wav'}", delete=False, dir=str(config.UPLOAD_DIR)) as tmp:
                    temp_source = tmp.name
                    tmp.write(data)
                source_path = temp_source
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False, dir=str(config.UPLOAD_DIR)) as tmp:
                temp_wav = tmp.name
            stt.convert_to_wav16k(source_path, temp_wav)
            duration = stt.wav16k_duration_seconds(temp_wav)
            if duration is not None and duration > config.UPLOAD_MAX_DURATION_SECONDS:
                raise RuntimeError(
                    f"audio duration {duration:.0f}s exceeds limit of {config.UPLOAD_MAX_DURATION_SECONDS:.0f}s"
                )
            return stt.transcribe(temp_wav)["text"]
        finally:
            for temp in (temp_wav, temp_source):
                if temp and os.path.exists(temp):
                    try:
                        os.unlink(temp)
                    except OSError:
                        logger.warning("Could not delete temp file %s", temp)
    data = _read_upload_bytes(path)
    if data is None:
        return None
    return data.decode("utf-8", errors="replace")


def run_upload_job(upload_id: str) -> None:
    db = SessionLocal()
    stage = "queued"
    try:
        upload = db.query(RawMemoryUpload).filter(RawMemoryUpload.upload_id == upload_id).first()
        if not upload:
            logger.warning("upload job: upload %s not found", upload_id)
            return

        upload.status = "queued"
        db.commit()

        ext = Path(upload.raw_s3_uri).suffix.lower().lstrip(".") if upload.raw_s3_uri else None
        is_audio = bool(ext and ext in config.AUDIO_EXTENSIONS)

        stage = "transcribing" if is_audio else "extracting"
        upload.status = stage
        db.commit()
        text = _obtain_text(upload)

        if text is None:
            upload.status = "ready"
            upload.error_message = None
            db.commit()
            logger.info("upload %s: no file attached — marked ready with 0 candidates", upload_id)
            return

        if not text.strip():
            upload.status = "failed"
            upload.error_message = "transcribing: the file produced no text (unsupported or empty audio?)"
            db.commit()
            return

        stage = "extracting"
        upload.status = "extracting"
        db.commit()
        candidates = extract_candidates(text, upload.source_type)

        for cand in candidates:
            db.add(EnhancedTextMemory(
                persona_id=upload.persona_id,
                upload_id=upload.upload_id,
                source_type=upload.source_type,
                context_prompt=cand.get("title"),
                persona_response=cand["text"],
                approved_for_llm_training=False,
            ))
        upload.status = "ready"
        upload.error_message = None
        db.commit()
        logger.info("upload %s: ready with %d candidates", upload_id, len(candidates))
    except Exception as exc:
        logger.exception("upload job failed during stage=%s", stage)
        try:
            upload = db.query(RawMemoryUpload).filter(RawMemoryUpload.upload_id == upload_id).first()
            if upload is not None:
                upload.status = "failed"
                upload.error_message = f"{stage}: {exc}"[:2000]
                db.commit()
        except Exception:
            logger.exception("upload job: could not record failure for %s", upload_id)
    finally:
        db.close()
