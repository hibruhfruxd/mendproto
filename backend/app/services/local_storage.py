from __future__ import annotations
import hashlib, mimetypes, os, re, shutil, uuid
from pathlib import Path
from typing import BinaryIO
from fastapi import HTTPException, UploadFile
from .. import config

AUDIO_MIME = {"audio/wav","audio/x-wav","audio/mpeg","audio/mp3","audio/mp4","audio/m4a","audio/x-m4a","audio/ogg","audio/webm"}
AUDIO_EXT = {"wav","mp3","m4a","ogg","webm"}
IMAGE_EXT = {"png","jpg","jpeg","webp"}
DOC_EXT = {"txt","md","pdf","json"}
SIGNATURES = {
  "wav": [b"RIFF"],
  "mp3": [b"ID3", b"\xff\xfb", b"\xff\xf3", b"\xff\xf2"],
  "m4a": [b"ftyp"],
  "ogg": [b"OggS"],
  "webm": [b"\x1a\x45\xdf\xa3"],
  "png": [b"\x89PNG\r\n\x1a\n"],
  "jpg": [b"\xff\xd8\xff"],
  "jpeg": [b"\xff\xd8\xff"],
  "pdf": [b"%PDF"],
}

def safe_ext(filename: str | None) -> str:
    return Path(filename or "").suffix.lower().lstrip(".")

def validate_audio_upload(filename: str | None, content: bytes, content_type: str | None) -> str:
    ext = safe_ext(filename)
    if ext not in AUDIO_EXT:
        raise HTTPException(status_code=415, detail=f"Unsupported audio format '.{ext}'. Allowed: {sorted(AUDIO_EXT)}")
    if len(content) > config.UPLOAD_MAX_BYTES:
        raise HTTPException(status_code=413, detail=f"File too large ({len(content)} bytes). Limit is {config.UPLOAD_MAX_BYTES} bytes.")
    head = content[:16]
    sigs = SIGNATURES.get(ext, [])
    if sigs and not any(head.startswith(s) or s in head for s in sigs):
        raise HTTPException(status_code=415, detail="File signature does not match extension")
    if content_type and content_type not in AUDIO_MIME and not content_type.startswith("audio/"):
        raise HTTPException(status_code=415, detail=f"Unsupported MIME type {content_type}")
    return ext

def ensure_user_persona_dirs(user_id: str, persona_id: str | None, kind: str) -> Path:
    p = re.compile(r"^[A-Za-z0-9_-]+$")
    if not p.match(user_id): raise HTTPException(status_code=400, detail="Invalid user_id")
    if persona_id and not p.match(persona_id): raise HTTPException(status_code=400, detail="Invalid persona_id")
    base = {"audio": config.AUDIO_STORAGE_DIR, "images": config.IMAGE_STORAGE_DIR, "documents": config.DOCUMENT_STORAGE_DIR}[kind]
    path = base / user_id / (persona_id or "_unassigned")
    if kind == "audio": path = path / "recordings"
    path.mkdir(parents=True, exist_ok=True)
    resolved = path.resolve()
    if base.resolve() not in resolved.parents and resolved != base.resolve():
        raise HTTPException(status_code=400, detail="Invalid storage path")
    return path

def save_bytes(user_id: str, persona_id: str | None, kind: str, original_filename: str | None, content: bytes) -> dict:
    ext = safe_ext(original_filename) or "bin"
    stored = f"{uuid.uuid4().hex}.{ext}"
    dest_dir = ensure_user_persona_dirs(user_id, persona_id, kind)
    dest = dest_dir / stored
    tmp = dest.with_suffix(dest.suffix + ".tmp")
    tmp.write_bytes(content)
    tmp.replace(dest)
    return {
        "file_path": str(dest),
        "stored_filename": stored,
        "original_filename": Path(original_filename or stored).name,
        "file_size": len(content),
        "mime_type": mimetypes.guess_type(str(dest))[0] or "application/octet-stream",
        "sha256": hashlib.sha256(content).hexdigest(),
    }

def delete_file(path: str | None) -> None:
    if not path: return
    p = Path(path)
    try:
        root = config.STORAGE_DIR.resolve()
        if p.exists() and root in p.resolve().parents:
            p.unlink()
    except Exception:
        pass
