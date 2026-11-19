# Migration plan: SQLite → Azure PostgreSQL + pgvector (design only — NOT executed)

**Status:** design document. No migration has been run, nothing in this repo migrates data.
**Current state:** SQLAlchemy models on SQLite (`DATABASE_URL`, env-configurable, default `sqlite:///./mendaly.db`); Mem0 with ChromaDB persisted at `CHROMA_PATH`; `nomic-embed-text` embedder (768 dims).
**Target state:** Azure Database for PostgreSQL (Flexible Server) + pgvector; Mem0 `pgvector` vector store; Alembic for schema migrations; **same embedder (`nomic-embed-text`), same 768 dimensions everywhere**.

Do not apply any of this to the current `backend/mendaly.db`. Work backwards from a *snapshot copy*.

---

## 0. Why this ordering

1. App tables → Postgres are independent of the vector store. Do them first.
2. Chroma → pgvector only matters once Mem0 talks to Postgres; Mem0 keeps its own tables and does not know about the app's schema.
3. Alembic should land **before** any schema drift, not after.

## 1. Azure PostgreSQL setup (prereq, manual)

- Azure Database for PostgreSQL **Flexible Server**, Burstable B2ms (2 vCPU/8 GB) is sufficient to start; enable **high availability** later.
- Postgres version 16+ (pgvector supported).
- Networking: **private access or firewall rule allowing only the backend VM's private IP**. No public 0.0.0.0/0 rule.
- Create the app database (`mendaly`) and a least-privilege user (`mendaly_app`).
- Enable the extension once, connected as an admin:
  ```sql
  CREATE EXTENSION IF NOT EXISTS vector;
  ```
- `sslmode=require` in the connection string (Flexible Server enforces TLS by default).

## 2. Application DB URL (already env-configurable — no code change needed)

`DATABASE_URL` is read from the environment (`backend/app/config.py`), and `database.py` only special-cases `sqlite` for the `PRAGMA foreign_keys=ON` hook; other drivers pass through untouched.

New value:

```
DATABASE_URL=postgresql+psycopg://mendaly_app:<password>@<server>.postgres.database.azure.com:5432/mendaly?sslmode=require
```

Dependency to add (pin when adopted, not now): `psycopg[binary,pool]==<pin>`.
Do **not** use `psycopg2-binary` for new work; Mem0's pgvector store works with either, but psycopg3 is the default path in current mem0ai.

## 3. Alembic introduction

1. `pip install alembic==<pin>`; `alembic init alembic` inside `backend/`.
2. `alembic.ini`: read URL from env (`sqlalchemy.url = %(DATABASE_URL)s` via `config.set_section_option` in `env.py`) — never hardcode credentials.
3. `alembic revision --autogenerate -m "baseline"` against an **empty** Postgres DB → review the generated file: it must create exactly the tables from `app/models.py` (users, user_consent_settings, user_privacy_settings, personas, persona_consent_logs, persona_synthesized_profiles, raw_memory_uploads, enhanced_text_memories, mendly_sessions, mendly_messages incl. the §24 voice columns).
4. `alembic stamp head` on the existing SQLite DB after cutover (schema identical) so later `alembic upgrade head` works.
5. CI check: `alembic upgrade head` on a scratch DB on every PR.

SQLite stays the default until the cutover; no `create_all` removal in this step (both coexist briefly; Alembic owns the future).

## 4. Schema transfer (SQLite → Postgres)

1. Quiesce writes (stop the backend; maintenance flag in nginx/Caddy).
2. Snapshot: `sqlite3 mendaly.db ".backup mendaly-cutover.db"`.
3. Create tables via Alembic on empty Postgres (`alembic upgrade head`).
4. Copy data, table by table, in FK order:
   `users → user_consent_settings → user_privacy_settings → personas → persona_consent_logs → persona_synthesized_profiles → raw_memory_uploads → enhanced_text_memories → mendly_sessions → mendly_messages`
   - Generic tool: `pgloader` (handles type mapping + COPY), or a short SQLAlchemy script reusing `app.models` metadata.
   - Watch: SQLite `BOOLEAN` (0/1) → Postgres `boolean`; naive datetimes → timestamptz (tag them UTC); SQLite JSON (stored as TEXT) → Postgres JSONB (cast `::jsonb`).
   - Preserve IDs exactly (`usr_*`, `per_*`, …) — Mem0 persona scoping uses `persona_id` as its user_id.
5. Row counts + spot checks (emails, persona counts, message counts, one random memory body).
6. Point `DATABASE_URL` at Postgres, restart, run the test suite against it (CI should run tests on Postgres too from this point).
7. Rollback: set `DATABASE_URL` back to the SQLite file; the SQLite file was never modified.

## 5. Vector store: Chroma → pgvector (Mem0)

**Keep `nomic-embed-text`. Do not switch embedders** — 768 dimensions must match end to end, and the empty first step (re-embedding everything) is cheaper than mixed-dimension debugging.

Mem0's store is configured in `backend/app/services/memory.py:_get_mem0()`; today: Chroma `collection_name=mendaly_memories`, `embedding_dims=768`.

```python
"vector_store": {
    "provider": "pgvector",
    "config": {
        "connection_string": "postgresql://mendaly_app:<password>@<server>.postgres.database.azure.com:5432/mendaly?sslmode=require",
        "collection_name": "mendaly_memories",
        "embedding_model_dims": 768,
        "hnsw": True,
    },
},
```

- Mem0 creates/uses its own table (collection) and runs `CREATE EXTENSION IF NOT EXISTS vector` itself; no manual table DDL needed. It can share the app database (same server, separate table) — acceptable for this scale.
- pgvector with 768 dims on HNSW is comfortable (2000-dim limit for HNSW on `vector` type; fine).
- **Old Chroma vectors are not portable row-by-row** (UUID keys, internal metadata). The migration path is *re-embedding*:
  1. Deploy with pgvector configured (empty collection).
  2. Run `backend/scripts/backfill_memories.py` again — it walks approved SQLite memories and re-adds them to Mem0. On pgvector this recreates all vectors from text.
  3. Verify: search a known memory via a staging persona; compare hit counts vs. Chroma backup; only then drop/archive `CHROMA_PATH`.
- Rollback: point Mem0 config back at Chroma; the Chroma folder was never deleted.

## 6. Data lifecycle after migration

- `backfill_memories.py` remains the canonical "reindex" tool (no embeddings stored in app tables → nothing else to migrate).
- Uploads/audio live in Blob Storage (post-§(blob) deployment), not the DB — unaffected by this plan.
- `raw_s3_uri` column name is vestigial naming; values are storage keys/paths. Rename only in a later Alembic revision with a compat shim, if ever.

## 7. Rehearsal checklist (do not skip)

- [ ] Restore the cutover snapshot to a scratch DB and practice the whole procedure once.
- [ ] Time the copy + reindex; if reindex of approved memories exceeds the maintenance window, section it by persona.
- [ ] Run `pytest` against Postgres in CI.
- [ ] Backup of Chroma folder taken *before* cutover (`storage/chroma/`).
- [ ] `alembic current` shows `head` on the production DB.

**Explicitly out of scope here:** application code changes, dropping SQLite, deleting Chroma, any data movement. This document is the plan; execution is a separate change.
