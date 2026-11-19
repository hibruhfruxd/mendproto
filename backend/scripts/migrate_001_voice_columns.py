"""Idempotent migration: add voice metadata columns to mendly_messages.

Adds (only if missing):
    voice_requested  BOOLEAN NOT NULL DEFAULT 0
    voice_status     VARCHAR NULL   -- processing | ready | failed | unavailable
    voice_audio_key  VARCHAR NULL

Usage:
    python scripts/migrate_001_voice_columns.py [path/to/mendaly.db]

Defaults to the DATABASE_URL from app config. Safe to re-run; prints every
step. Does NOT touch rows other than adding the new columns.
"""

import sqlite3
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import config  # noqa: E402


def db_path() -> str:
    if len(sys.argv) > 1:
        return sys.argv[1]
    url = config.DATABASE_URL
    if not url.startswith("sqlite:///"):
        raise RuntimeError(f"This migration only supports sqlite, got {url!r}")
    return url.removeprefix("sqlite:///")


def main() -> None:
    path = db_path()
    print(f"Migrating {path}")
    conn = sqlite3.connect(path)
    try:
        cols = {row[1] for row in conn.execute("PRAGMA table_info(mendly_messages)")}
        if not cols:
            raise RuntimeError("table mendly_messages not found")
        statements = []
        if "voice_requested" not in cols:
            statements.append("ALTER TABLE mendly_messages ADD COLUMN voice_requested BOOLEAN NOT NULL DEFAULT 0")
        if "voice_status" not in cols:
            statements.append("ALTER TABLE mendly_messages ADD COLUMN voice_status VARCHAR")
        if "voice_audio_key" not in cols:
            statements.append("ALTER TABLE mendly_messages ADD COLUMN voice_audio_key VARCHAR")
        if not statements:
            print("Nothing to do — all columns already present.")
            return
        for stmt in statements:
            print(f"  {stmt}")
            conn.execute(stmt)
        conn.commit()
        print("Done. Existing rows have voice_requested=0, voice_status=NULL.")
    finally:
        conn.close()


if __name__ == "__main__":
    main()
