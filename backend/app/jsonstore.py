import json
from datetime import datetime

from sqlalchemy import DateTime

from .config import JSON_STORE_PATH
from .database import Base, engine

TABLE_ORDER = [
    "users",
    "user_consent_settings",
    "user_privacy_settings",
    "personas",
    "persona_consent_logs",
    "persona_synthesized_profiles",
    "raw_memory_uploads",
    "enhanced_text_memories",
    "mendly_sessions",
    "mendly_messages",
]


def _serialize(value):
    if isinstance(value, datetime):
        return value.isoformat()
    return value


def _parse_value(column, value):
    if value is None:
        return None
    if isinstance(column.type, DateTime) and isinstance(value, str):
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    return value


def export_store():
    JSON_STORE_PATH.parent.mkdir(parents=True, exist_ok=True)
    data = {}
    with engine.connect() as conn:
        for name in TABLE_ORDER:
            table = Base.metadata.tables.get(name)
            if table is None:
                continue
            rows = conn.execute(table.select()).mappings().all()
            data[name] = [{k: _serialize(v) for k, v in row.items()} for row in rows]
    JSON_STORE_PATH.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")


def import_store() -> bool:
    if not JSON_STORE_PATH.exists():
        return False
    raw = JSON_STORE_PATH.read_text(encoding="utf-8").strip()
    if not raw:
        return False
    data = json.loads(raw)
    with engine.begin() as conn:
        for name in reversed(TABLE_ORDER):
            table = Base.metadata.tables.get(name)
            if table is not None:
                conn.execute(table.delete())
        for name in TABLE_ORDER:
            table = Base.metadata.tables.get(name)
            rows = data.get(name) or []
            if table is None or not rows:
                continue
            parsed = []
            for row in rows:
                cleaned = {k: v for k, v in row.items() if k in table.columns}
                cleaned = {col.name: _parse_value(col, cleaned.get(col.name)) for col in table.columns if col.name in cleaned}
                parsed.append(cleaned)
            if parsed:
                conn.execute(table.insert(), parsed)
    return True
