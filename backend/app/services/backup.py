from __future__ import annotations
import json, os, shutil, sqlite3
from datetime import datetime, timezone
from pathlib import Path
from .. import config

def _db_path() -> Path:
    url = config.DATABASE_URL
    if url.startswith("sqlite:///"):
        p = url.replace("sqlite:///", "", 1)
        return Path(p)
    raise RuntimeError("Backup utility currently supports SQLite DATABASE_URL only")

def backup(dest: str | Path | None = None) -> Path:
    ts = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    root = Path(dest) if dest else config.BACKUP_DIR / ts
    if root.exists() and any(root.iterdir()):
        raise RuntimeError(f"Backup destination not empty: {root}")
    root.mkdir(parents=True, exist_ok=True)
    db_path = _db_path()
    db_out = root / "db" / db_path.name
    db_out.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        src = sqlite3.connect(str(db_path))
        dst = sqlite3.connect(str(db_out))
        try:
            src.backup(dst)
        finally:
            dst.close(); src.close()
    for name, src_dir in [("storage", config.STORAGE_DIR), ("chroma", config.CHROMA_PATH)]:
        if src_dir.exists():
            shutil.copytree(src_dir, root / name, dirs_exist_ok=True)
    manifest = {"created_at": ts, "db": str(db_path), "storage": str(config.STORAGE_DIR), "chroma": str(config.CHROMA_PATH)}
    (root / "manifest.json").write_text(json.dumps(manifest, indent=2), encoding="utf-8")
    return root

def restore(src: str | Path, force: bool = False, confirm: str | None = None) -> dict:
    src = Path(src)
    if not src.exists(): raise RuntimeError(f"Backup not found: {src}")
    db_path = _db_path()
    if db_path.exists() and not force:
        raise RuntimeError("Target DB exists; pass force=True and confirm='RESTORE_OVERWRITE' after backup")
    if force and confirm != "RESTORE_OVERWRITE":
        raise RuntimeError("Refusing restore: confirm='RESTORE_OVERWRITE' required when force=True")
    db_backup = next((src/"db").glob("*.db"), None)
    if not db_backup: raise RuntimeError("No db backup found")
    db_path.parent.mkdir(parents=True, exist_ok=True)
    sconn = sqlite3.connect(str(db_backup))
    dconn = sqlite3.connect(str(db_path))
    try:
        sconn.backup(dconn)
    finally:
        dconn.close(); sconn.close()
    for name, target in [("storage", config.STORAGE_DIR), ("chroma", config.CHROMA_PATH)]:
        sdir = src / name
        if not sdir.exists():
            continue
        target.mkdir(parents=True, exist_ok=True)
        for child in sdir.rglob("*"):
            if child.is_file():
                rel = child.relative_to(sdir)
                out = target / rel
                out.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(child, out)
    return {"ok": True, "restored_from": str(src)}

def reconcile(db_session) -> dict:
    from ..models import AudioRecord, RawMemoryUpload
    missing = []
    for r in db_session.query(AudioRecord).all():
        if r.file_path and not Path(r.file_path).exists():
            missing.append({"type":"audio_record","id":r.id,"path":r.file_path})
    for u in db_session.query(RawMemoryUpload).all():
        p = u.raw_s3_uri
        if p and os.path.exists(p) is False and not p.startswith("uploads/") and not p.startswith("audio/"):
            # storage keys may be checked differently; skip obvious keys
            if Path(p).drive or p.startswith("/"):
                missing.append({"type":"upload","id":u.upload_id,"path":p})
    referenced = set()
    for r in db_session.query(AudioRecord).all():
        if r.file_path: referenced.add(str(Path(r.file_path).resolve()))
    orphans = []
    audio_root = config.AUDIO_STORAGE_DIR
    if audio_root.exists():
        for f in audio_root.rglob("*"):
            if f.is_file() and str(f.resolve()) not in referenced:
                orphans.append(str(f))
    return {"missing_files": missing, "orphan_files": orphans[:200], "orphan_count": len(orphans)}
