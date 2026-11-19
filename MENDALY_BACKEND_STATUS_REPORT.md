# Mendaly AI — Backend Technical Status Report

**Audit date:** 2026-11-19
**Auditor role:** Senior Backend Architect / AI/ML Engineer / Database Architect / Code Auditor
**Scope:** Full repository at `D:\mendaly` (backend, frontend, `ml/`)
**Mode:** AUDIT-ONLY — no project files were modified, nothing was installed, no migrations were run.

Status labels used throughout:
`IMPLEMENTED AND VERIFIED` · `IMPLEMENTED BUT UNVERIFIED` · `PARTIALLY IMPLEMENTED` · `NOT IMPLEMENTED` · `BLOCKED`

---

## 1. Executive Summary

Mendaly is a very early-stage, single-developer prototype: an Expo/React Native mobile app ("Mendly") backed by a small FastAPI + SQLAlchemy + SQLite service. One git commit exists and it tracks only `README.md` — **none of the application code is committed to git** (`git status` shows `backend/`, `frontend/`, `ml/` as untracked; there is no `.gitignore`).

What actually exists and works:

- A FastAPI backend that **starts and serves requests** (verified in a throwaway copy of the project, not the original files): health check, signup/login, persona CRUD-ish endpoints, memory approval/revocation, message listing, a chat endpoint that falls back to a hard-coded rule-based reply (Ollama is not installed/reachable), file upload with SHA-256 hashing, and a **simulated** upload "pipeline" driven by wall-clock time rather than any ETL work.
- A clean relational schema (users, personas, consent logs, synthesized profiles, uploads, memories, sessions, messages) that supports multiple personas per user.
- A React Native/Expo frontend that talks to the backend over HTTP; it auto-logs-in with a hard-coded test account and falls back to a local guest session.

What does **not** exist:

- **No vector database is implemented or configured.** `chromadb` / `pgvector` are installed in the machine's global Python environment but are imported nowhere in the codebase and declared nowhere in `requirements.txt`. Memory retrieval is crude keyword-overlap scoring with a recency fallback.
- **No embeddings, chunking, similarity search, or RAG context injection** anywhere in the code.
- **No LLM is actually reachable.** Optional Ollama integration exists in `persona_engine.py` (non-streaming, first-installed-model), but Ollama is not installed on this machine and port 11434 is closed. Every chat reply is the rule-based "offline reply".
- **No speech-to-text, text-to-speech, voice cloning, or audio processing of any kind.** `ml/` contains only an empty `.gitkeep`.
- **No authentication tokens/sessions.** `user_id` is passed bare in URL paths; `DEV_AUTH_BYPASS` defaults to `true` and auto-creates an account for *any* email with *any* password. There is no authorization: any client can read/write any user's data by guessing/enumerating IDs.
- **No memory extraction, importance scoring, consolidation, or editing endpoints.** Memories can only be created via a fake upload placeholder flow or manual approve, and deleted. Uploads generate three literal "Candidate memory #N (placeholder until the ETL pipeline is connected)" rows after 10 elapsed seconds.
- **No Azure integration whatsoever** (no SDKs imported, no config keys, no credentials).
- **No tests, no CI, no lint/typecheck config, no migrations** (Alembic is installed but unconfigured; schema is `create_all`).
- The upload pipeline and "memory approval" flow are UI/API scaffolding for a future ETL, not a functioning ML pipeline.

Bottom line: there is a working **CRUD scaffold** with a coherent domain model, plus a **frontend that is wired to it**. Everything that would make it "AI" — LLM serving, RAG, memory learning, voice, Azure — is either absent or a time-based placeholder. A parallel, unrelated project lives at `D:\source\backend` (pip editable install `source 0.1.0`) and must not be confused with this codebase.

---

## 2. Existing Architecture

| Layer | Technology | Evidence |
|---|---|---|
| Mobile frontend | Expo SDK 58 / React Native 0.88.1 / React 19.3.0, JavaScript (not TS) | `frontend/package.json`, `frontend/app.json` |
| Navigation | @react-navigation bottom-tabs + native-stack | `frontend/package.json`, `frontend/App.jsx`, `frontend/src/screens/index.js` |
| API client | `fetch` wrapper, no auth headers | `frontend/src/api/index.js:1-88` |
| Client state | React Context (`AppContext`, `ThemeContext`), AsyncStorage only for theme | `frontend/src/context/AppContext.js`, `frontend/src/context/ThemeContext.js` |
| Backend | FastAPI 0.140 (installed; declared `>=0.118`) + Uvicorn 0.51 | `backend/app/main.py:10`, `backend/requirements.txt` |
| ORM / DB | SQLAlchemy 2.0.50 + SQLite file `backend/mendaly.db` (~120 KB) | `backend/app/database.py`, `backend/app/models.py` |
| JSON mirror store | Whole-DB export/import to `backend/storage/data.json` on startup and after every mutating request | `backend/app/jsonstore.py:37-74`, `backend/app/main.py:20-35` |
| Auth | PBKDF2-HMAC-SHA256 password hashing (200k iterations), hand-rolled; **no tokens** | `backend/app/security.py` |
| LLM | Optional Ollama HTTP chat call (non-streaming) with rule-based fallback | `backend/app/persona_engine.py:74-145` |
| Memory retrieval | Keyword token overlap + recency fallback (not vector) | `backend/app/persona_engine.py:14-41` |
| Async/workers | None (no Celery/RQ/queues/background tasks) | — |
| ML folder | Empty (`ml/.gitkeep`) | `ml/` |
| Migrations | None (Alembic installed globally but unconfigured) | `backend/app/database.py:31-33` |
| Tests/CI | None | — |

**Data flow today:** Expo app → HTTP (JSON, `EXPO_PUBLIC_API_URL`) → FastAPI routers → SQLAlchemy → SQLite (`mendaly.db`); after each successful mutating call the entire DB is re-serialized to `storage/data.json` (plaintext, includes password hashes). Chat calls go: user text → load persona + profile → keyword-score approved memories → build system prompt → call Ollama (`/api/chat`) if reachable, else rule-based sentence → persist both messages.

**Frontend ↔ backend connection:** Works by HTTP with a hard-coded base URL in `frontend/.env` → `EXPO_PUBLIC_API_URL=http://192.168.29.242:8000` (a LAN IP). No TLS, no auth token; backend CORS is `allow_origins=["*"]` (`backend/app/main.py:12-18`).

---

## 3. Project Directory Structure

(Excludes `node_modules/`, `.git/`, `.expo/`, `dist/`, caches. `frontend/node_modules` is present on disk but excluded.)

```
D:\mendaly
├── README.md                      # 3 lines, placeholder
├── backend/
│   ├── .env.example               # DATABASE_URL, UPLOAD_DIR, JSON_STORE_PATH, DEV_AUTH_BYPASS=true, OLLAMA_*
│   ├── requirements.txt           # 5 packages only (see §12)
│   ├── mendaly.db                 # SQLite, ~120 KB, untracked by git
│   ├── storage/
│   │   ├── data.json              # 6 122 bytes; full JSON mirror of DB incl. password_hash (untracked)
│   │   └── uploads/               # empty except .gitkeep
│   └── app/
│       ├── __init__.py
│       ├── main.py                # FastAPI app, CORS '*', startup init/seed/export, /health, /admin/export, /admin/import
│       ├── config.py              # env config (incl. DEV_AUTH_BYPASS default "true")
│       ├── database.py            # engine/session/Base, SQLite PRAGMA foreign_keys=ON
│       ├── models.py              # 10 tables (see §5)
│       ├── schemas.py             # Pydantic request models
│       ├── serializers.py         # persona/memory/message → dict (no secrets)
│       ├── security.py            # PBKDF2 hash/verify
│       ├── jsonstore.py           # whole-DB JSON export/import
│       ├── seed.py                # seeds test@mendaly.dev / test123 + "Ammi" persona on empty DB
│       ├── persona_engine.py      # prompt build + Ollama call + keyword retrieval + rule-based fallback
│       └── routers/
│           ├── __init__.py
│           ├── auth.py            # POST /auth/signup, /auth/login
│           ├── users.py           # PUT /users/{id}/consent|privacy, DELETE /users/{id}, POST /users/{id}/export (no-op)
│           ├── personas.py        # GET/POST /users/{id}/personas, DELETE /personas/{id}
│           ├── memories.py        # GET /users/{id}/memories, POST .../memories/approve, DELETE /memories/{id}
│           ├── uploads.py         # POST /personas/{id}/uploads, GET /uploads/{id}/status, POST /uploads/{id}/pause, GET /uploads/{id}/candidates
│           └── chat.py            # GET /personas/{id}/messages, POST /personas/{id}/chat
├── frontend/
│   ├── App.jsx, index.js, app.json, jsconfig.json, package.json, package-lock.json
│   ├── .env                       # EXPO_PUBLIC_API_URL=http://192.168.29.242:8000
│   ├── assets/ (logo.jpeg, image.png)
│   └── src/
│       ├── api/index.js           # fetch-based client for every backend endpoint
│       ├── context/AppContext.js  # app state; AUTO-LOGIN with hard-coded test@mendaly.dev/test123 (lines 65-68); guest fallback
│       ├── context/ThemeContext.js
│       ├── components/            # AppLogo, Icon, Input, MendlyMark, Screen, ScreenHeader, ThemeSettings, UserAvatar, ui.js, index.js
│       ├── screens/               # AuthScreens, SplashScreen, HomeScreen, PersonasScreen, PersonaChatScreen,
│       │                          # PersonaMakerScreens, AddMemoryScreens, MemoriesScreens, ProfileScreens,
│       │                          # SettingsScreen, ConsentSettingsScreen, index.js
│       ├── theme/ (index.js, palette.js, responsive.js)
│       └── utils.js
└── ml/                            # .gitkeep only — no models, no code
```

No tests exist anywhere (`test_*.py`, `*.test.*`: zero matches). No CI config. No `.gitignore`. Git history: one commit (`fea5ce2 first commit`) containing only `README.md`.

---

## 4. Backend Implementation Status

**Framework:** FastAPI — `backend/app/main.py:10`. **It starts** (verified, see §13).

### Endpoint inventory and status

| Method & path | File:line | Status | Notes |
|---|---|---|---|
| GET /health | main.py:45 | IMPLEMENTED AND VERIFIED | `{"status":"ok"}` |
| GET /admin/export | main.py:50 | PARTIALLY IMPLEMENTED | Triggers full JSON export; unauthenticated admin endpoint |
| POST /admin/import | main.py:56 | PARTIALLY IMPLEMENTED | **Destructive** import: deletes and re-inserts every row from `data.json`; unauthenticated |
| POST /auth/signup | routers/auth.py:13 | IMPLEMENTED AND VERIFIED | No email validation beyond length; sets `ethics_policy_accepted=True` unconditionally |
| POST /auth/login | routers/auth.py:29 | IMPLEMENTED AND VERIFIED (dev mode) | With default `DEV_AUTH_BYPASS=true`, **any password is accepted and unknown emails are auto-provisioned** (lines 33-44). Real password check only runs when bypass is off |
| PUT /users/{id}/consent | routers/users.py:19 | IMPLEMENTED AND VERIFIED | Upserts consent row |
| PUT /users/{id}/privacy | routers/users.py:34 | PARTIALLY IMPLEMENTED | Signature is `payload: dict[str, Any]` — **arbitrary, unvalidated JSON** merged into the stored settings blob; the `PrivacyPrefs` schema (`schemas.py:62`) is defined but never used |
| DELETE /users/{id} | routers/users.py:47 | IMPLEMENTED AND VERIFIED | Deletes consent/privacy rows then personas then user; relies on ORM cascades for messages/memories/sessions/uploads |
| POST /users/{id}/export | routers/users.py:59 | NOT IMPLEMENTED | Returns `True`; does not export anything |
| GET /users/{id}/personas | routers/personas.py:19 | IMPLEMENTED AND VERIFIED | |
| POST /users/{id}/personas | routers/personas.py:27 | IMPLEMENTED AND VERIFIED | Creates persona + consent log + synthesized profile |
| DELETE /personas/{id} | routers/personas.py:70 | IMPLEMENTED AND VERIFIED | Hard delete; cascades |
| GET /users/{id}/memories | routers/memories.py:14 | IMPLEMENTED AND VERIFIED | Only approved memories |
| POST /personas/{id}/memories/approve | routers/memories.py:28 | IMPLEMENTED BUT UNVERIFIED | Creates/approves memories; `hideDates` regex scrub is the only "privacy" transform; no edit endpoint for existing memory text |
| DELETE /memories/{id} | routers/memories.py:75 | IMPLEMENTED AND VERIFIED | Hard delete (the only "correction/deletion" mechanism) |
| POST /personas/{id}/uploads | routers/uploads.py:54 | IMPLEMENTED AND VERIFIED | Stores file to `UPLOAD_DIR` with sha256; no size/type/virus validation |
| GET /uploads/{id}/status | routers/uploads.py:98 | PARTIALLY IMPLEMENTED | **Fake pipeline**: stage derived from elapsed seconds since `created_at` (2 s→queued, 4 s→extracting, 6 s→enhancing, 8 s→embedding, 10 s→ready_for_training), `uploads.py:15-34` |
| POST /uploads/{id}/pause | routers/uploads.py:114 | IMPLEMENTED AND VERIFIED | Sets `paused=True`; does not resume |
| GET /uploads/{id}/candidates | routers/uploads.py:125 | PARTIALLY IMPLEMENTED | After 10 s, inserts 3 literal placeholder rows (`"Candidate memory #N from {file} (placeholder until the ETL pipeline is connected)"`, `uploads.py:37-51`) |
| GET /personas/{id}/messages | routers/chat.py:29 | IMPLEMENTED AND VERIFIED | No persona↔user ownership check |
| POST /personas/{id}/chat | routers/chat.py:43 | IMPLEMENTED AND VERIFIED (fallback path) | Calls `generate_reply` → keyword retrieval + Ollama or rule-based fallback. Reply is synchronous; no streaming |

### Cross-cutting gaps

- **Request validation:** exists via Pydantic for signup/login/persona/memory/chat routes; absent for `/users/{id}/privacy` (raw dict) and loose for `MemoryItem` (all-optional fields).
- **Error handling:** routers raise `HTTPException` 404/409/401; no global exception handler; the JSON-store middleware swallows all export errors (`main.py:31-34`); `generate_reply` catches *all* exceptions and silently returns a canned line (`persona_engine.py:144-145`) — LLM failures are indistinguishable from success.
- **Authentication:** NOT implemented on any route (no token/session/cookie checks). `DEV_AUTH_BYPASS` default `true` (`config.py:11`, `.env.example:4`).
- **User-specific data isolation:** does NOT exist. All queries filter by path-parameter IDs only (e.g. `chat.py:31`, `memories.py:19-24`); any caller can read/modify/delete any user's personas, messages, memories by ID.
- **Async processing:** NOT implemented (no background tasks, no worker, no queue). The upload pipeline is a wall-clock illusion.
- **Streaming:** NOT implemented (`stream: False` hard-coded, `persona_engine.py:138`).
- **Pagination:** none (messages/memories loaded fully).
- **Separation of concerns:** reasonable (routers/models/schemas/serializers/engine). Single global `SessionLocal` pattern is fine.
- The legacy persona replies stored in `mendaly.db` contain the string *"The ML persona engine is not connected yet — this is a placeholder reply."* and *"(offline reply)"* — direct evidence the LLM path was never live.

---

## 5. Database and Storage Status

**Technology:** SQLite via SQLAlchemy 2.0 (`database.py`), file `backend/mendaly.db`. FK enforcement enabled via `PRAGMA foreign_keys=ON` (`database.py:9-14`). No server DB, no connection pooling beyond defaults.

**Schema / tables / relationships** (`models.py`):

| Table | Key columns | Relationships |
|---|---|---|
| `users` | `user_id` PK (`usr_…`), unique `email`, `full_name`, `password_hash`, `ethics_policy_accepted`, `created_at` | 1—N personas |
| `user_consent_settings` | `user_id` PK/FK→users, `store_memories`, `voice`, `persona_sharing`, `improve` | 1—1 |
| `user_privacy_settings` | `user_id` PK/FK→users, `settings` JSON | 1—1 |
| `personas` | `persona_id` PK (`per_…`), FK `user_id`, `display_name`, `relationship_label`, `avatar_initial`, `is_voice_enabled`, `consent_verified`, `last_talked_at` | N—1 user; 1—N memories/messages/sessions/uploads/consent logs; 1—1 profile |
| `persona_consent_logs` | `log_id` PK, FKs `persona_id`, `user_id`, `owns_data_rights`, `acknowledges_ai_not_real_person` | audit trail |
| `persona_synthesized_profiles` | `persona_id` PK/FK, `core_system_prompt`, `speaking_style_summary`, JSON `emotional_traits`/`language_mix`/`avoid_topics`, `tone`, `formality`, `humour`, `memory_depth`, `time_limit_min` | 1—1 persona |
| `raw_memory_uploads` | `upload_id` PK, FKs `persona_id`, `user_id`, `source_type`, `original_filename`, `raw_s3_uri` (actually a **local fs path**), `file_sha256_hash`, `status`, `paused`, `error_message` | the upload queue rows |
| `enhanced_text_memories` | `memory_id` PK, FKs `persona_id`, nullable `upload_id` (ON DELETE SET NULL), `source_type`, `context_prompt`, `persona_response`, `approved_for_llm_training`, `original_timestamp`, `approved_at` | "memories" |
| `mendly_sessions` | `session_id` PK, FKs `persona_id`, `user_id` | chat sessions |
| `mendly_messages` | `message_id` PK, FKs `persona_id`, `session_id` (CASCADE), `sender` ('user'/'persona_ai'), `message_text`, `created_at` | chat log |

**Multi-user:** Yes at schema level (`personas.user_id`, per-user consent/privacy). **Multi-persona per user:** Yes (1—N). **Isolation enforcement:** No — no ownership checks in any route.

**Conversation storage:** `mendly_messages` (full text) + `mendly_sessions`. **Memory storage:** `enhanced_text_memories`. **Audio/media metadata:** `raw_memory_uploads` (filename, hash, fake `raw_s3_uri`); binary files under `backend/storage/uploads/`. **Vector store:** none. **Memory importance/decay/consolidation:** none.

**Migrations:** NONE. Schema is created by `Base.metadata.create_all` at import time (`database.py:30-33`). Alembic installed globally but zero migration scripts; any schema change on an existing DB silently does nothing.

**Persistence / backup:** The `jsonstore.py` mechanism exports the whole DB to `storage/data.json` on startup and after every successful mutating HTTP request (`main.py:27-35`), and on startup **deletes all rows and re-inserts from `data.json` if present** (`main.py:21`, `jsonstore.py:50-74`). Consequences:

- `data.json` is a plaintext copy of the DB including `password_hash` — readable by anyone with file access; it is currently present on disk (6 122 bytes, verified) and contains the seed user's pbkdf2 hash.
- The import-on-start is destructive and last-writer-wins against whatever is in `data.json`; a stale/corrupt `data.json` silently overwrites the SQLite state at boot.
- O(N) rewrite of the entire DB per mutating request — fine at seed scale, untenable in production.
- Export errors are swallowed (`main.py:33-34`), so drift between DB and JSON goes unnoticed.
- `/admin/export` and `/admin/import` are unauthenticated remote triggers of the same.

**Duplicate/unused implementations:**

- `schemas.PrivacyPrefs` defined but unused (`users.py` takes raw dict).
- `Persona.uploads`, `Persona.sessions`, `Persona.consent_logs` relationships use `cascade="all, delete-orphan"` without `back_populates` (works, but inconsistent with the rest).
- Global pip environment contains a full **unused** AI stack (see §12) — code never imports it.
- `ml/` is empty; the "ML persona engine" referenced in stored seed messages does not exist.
- `mendaly.db` and `storage/data.json` are both present and can disagree (currently consistent because both come from the same seed, but there is no integrity guarantee).
- An unrelated editable-install project `source 0.1.0` (`D:\source\backend`) is registered in the same global Python environment — dependency confusion risk, not part of this repo.

---

## 6. Vector Database and RAG Status

**None of the RAG components exist in code.** Verdict per component:

| Component | Status | Location / details | Missing |
|---|---|---|---|
| Vector DB (Chroma/pgvector/Azure AI Search) | **NOT IMPLEMENTED** | No imports anywhere; `requirements.txt` has no vector dependency. `chromadb 1.5.9` and `pgvector 0.5.0` happen to be installed in the machine's *global* pip env but are never imported (grep: zero hits outside unrelated `persona_engine.py` text matches) | Choice, client, collection/table, lifecycle |
| Embedding model | **NOT IMPLEMENTED** | `sentence-transformers 5.6.1` installed globally, unused | Model selection, loading, embedding function |
| Text chunking | **NOT IMPLEMENTED** | — | Chunker (size/overlap), document parsing (PDF/docx/audio) |
| Embedding generation | **NOT IMPLEMENTED** | — | Batch embed job on upload |
| Vector insertion | **NOT IMPLEMENTED** | Upload "pipeline" fakes an `embedding` stage via elapsed seconds (`uploads.py:20`) | Real insert with metadata |
| Similarity search | **NOT IMPLEMENTED** | `persona_engine.py:18-41` does keyword-token overlap scoring with recency fallback | Cosine/ANN search, top-k by similarity |
| Metadata filtering | **NOT IMPLEMENTED** (only `persona_id` + `approved_for_llm_training` SQL filter) | `persona_engine.py:21-27` | Filters by source_type, date, consent |
| Retrieval-augmented generation | **PARTIALLY IMPLEMENTED** (shape only) | Memories are retrieved and injected into the prompt (`persona_engine.py:43-71`, esp. lines 64-69) — but retrieval is lexical, recall is poor, no re-ranking | Real retrieval pipeline |
| Context injection into LLM prompts | IMPLEMENTED BUT UNVERIFIED | `build_system_prompt` appends up to 4 memories, bodies truncated to 300 chars | Token budgeting, dedup |
| Memory extraction (from chats/uploads) | **NOT IMPLEMENTED** | `ensure_placeholder_candidates` inserts fake rows (`uploads.py:37-51`) | LLM/NLP extraction pipeline |
| Memory updating / deletion | Deletion only (`DELETE /memories/{id}`) | No update/edit endpoint; no merge/consolidation | Edit, merge, decay |
| User/persona isolation in retrieval | PARTIALLY IMPLEMENTED (SQL filter by `persona_id`) | `persona_engine.py:22-25` | Authz layer; vector metadata filtering once a store exists |
| Tested | **NO tests exist anywhere** | — | — |

**Explicit statement:** The project does **not** have RAG. Installing chromadb/pgvector in the global environment was never wired into this codebase. What exists is prompt stuffing of up to 4 approved memories selected by keyword overlap, which is a reasonable seed of the pattern but not retrieval.

---

## 7. LLM Integration Status

| Aspect | Finding |
|---|---|
| Provider | **Ollama (local, optional)** via raw `urllib.request` — no SDK; `persona_engine.py:74-91` |
| Model name/version | Configurable via `OLLAMA_MODEL`; **empty default** → "first installed model" (`/api/tags`). No model is installed on this machine; the exact model used in any environment is not pinned or discoverable |
| API endpoint | `OLLAMA_BASE_URL` default `http://127.0.0.1:11434` (`config.py:13`); `POST /api/chat` |
| Deployment | Local only (no cloud LLM, no Azure OpenAI) |
| Prompt templates | `build_system_prompt` (`persona_engine.py:43-71`): persona name/relationship, AI-disclosure instruction, profile fields (core prompt, speaking style, tone/formality/humour/memory depth, emotional traits, language mix, avoid-topics), 4-sentence style cap, retrieved-memory block, "don't invent facts" guard. Decent hand-written template; single fixed template; no versioning |
| Conversation history | Last 8 messages (`order_by created_at desc limit 8`), reversed, mapped sender→role (`persona_engine.py:117-129`). No session scoping (loads across all sessions of the persona), **no context-window budgeting, no summarization/compaction** |
| Streaming | **NOT supported** (`"stream": False`, line 138); HTTP path returns complete reply |
| Temperature | 0.8 (`options`) |
| Error/fallback handling | `try/except Exception` around model pick + call → rule-based canned reply (`_rule_based_reply`, lines 94-103, 131-145). Silent; logs nothing; user cannot tell an LLM answered vs. a canned string |
| Remote calls | Blocking `urllib` call inside a sync FastAPI endpoint — ties up the worker for the whole generation; 90 s default timeout (`OLLAMA_TIMEOUT`) |
| Persona memory use | Yes: approved memories for the persona are injected into the system prompt (see §6) |
| Ollama reachability today | **BLOCKED** — port 11434 closed; `ollama` binary not on PATH; `pip list` shows no `ollama` package |
| Verified working | Chat endpoint returns the fallback reply (verified in temp copy, §13). LLM path itself has **never been shown to work**; stored DB messages contain "(offline reply)" markers |

**Status label: PARTIALLY IMPLEMENTED / BLOCKED in this environment.** Code path exists and is coherent; no model is installed or reachable, so nothing generated by an LLM has ever been served by this deployment.

---

## 8. Voice and Audio Status

| Capability | Status | Evidence |
|---|---|---|
| Audio upload via API | PARTIALLY IMPLEMENTED | Generic file upload accepts any bytes incl. audio (`uploads.py:54-95`) — no MIME/extension validation, no audio decoding |
| Audio storage | PARTIALLY IMPLEMENTED | Files written to `backend/storage/uploads/` with `{upload_id}_{name}`; hash recorded |
| Speech-to-text (Whisper etc.) | **NOT IMPLEMENTED** | No import of whisper/openai-whisper/faster-whisper/transformers ASR anywhere; `UPLOAD_DIR` empty |
| Transcription model loading | **NOT IMPLEMENTED** | `ml/` is empty; no model files anywhere in repo |
| Voice cloning | **NOT IMPLEMENTED** | Nothing |
| Text-to-speech / voice synthesis | **NOT IMPLEMENTED** | Nothing; `is_voice_enabled` flag exists on personas (`models.py:56`) but no engine consumes it |
| Voice reference management | **NOT IMPLEMENTED** | No reference-audio table/store |
| Audio streaming / playback | **NOT IMPLEMENTED** | Frontend has no audio recording/playback code (only labels: "Voice recording", "Two-way audio" in `AddMemoryScreens.jsx:11-12`, `utils.js`, `MemoriesScreens.jsx` filter) |
| Voice↔persona association | Schema-only (`Persona.is_voice_enabled`, consent setting `voice`) | `models.py:56`, `schemas.ConsentPrefs.voice` |
| Dependencies declared | **0** voice/audio deps in `requirements.txt` | `sounddevice 0.5.6` is installed globally but unused |

Seed data contains a *text description of* a voice note ("A recording of her singing a ghazal…") — content, not audio.

**Status label: NOT IMPLEMENTED (scaffolding only: an upload box and two boolean flags).**

---

## 9. Adaptive Memory and Personality System Status

| Requirement | Status | Evidence / notes |
|---|---|---|
| Extract facts from conversations | **NOT IMPLEMENTED** | Chat messages are stored verbatim only |
| Recognize people/relationships | **NOT IMPLEMENTED** | Persona has a single free-text `relationship_label`; no entity graph |
| Extract events/experiences | **NOT IMPLEMENTED** | Only via manual approval of upload "candidates" (which are fake placeholders) |
| Identify communication patterns | **NOT IMPLEMENTED** | `speaking_style_summary` is a hand-set string (e.g. seeded "tone=Warm; formality=medium; humour=gentle"); never derived from data |
| Maintain user profiles | **NOT IMPLEMENTED** | User = name+email+password only; no profile enrichment |
| Update persona profiles | PARTIALLY IMPLEMENTED | Profile row created at persona creation from the wizard draft (`personas.py:53-63`); **no** learning or update endpoint afterwards |
| Learn vocabulary/language preferences | **NOT IMPLEMENTED** | `language_mix` is set manually at creation; never inferred |
| Memory importance scoring | **NOT IMPLEMENTED** | No score column on `enhanced_text_memories` |
| Memory consolidation/dedup/decay | **NOT IMPLEMENTED** | — |
| User-controlled memory correction | **NOT IMPLEMENTED** (no edit) | Only delete (`memories.py:75`) and approve |
| User-controlled memory deletion | **IMPLEMENTED AND VERIFIED** | `DELETE /memories/{id}`; also cascades on persona/user delete |
| Approval gating before LLM use | **IMPLEMENTED AND VERIFIED** | `approved_for_llm_training` flag; retrieval filters on it (`persona_engine.py:24`) |
| Consent logging for persona creation | **IMPLEMENTED AND VERIFIED** | `persona_consent_logs` |
| "Learning" via neural nets | Explicitly not required; fine — but **no consolidation substitute exists either** | — |

What exists is a **consent-gated memory store** with prompt injection. What is missing is everything that makes it "adaptive": extraction, scoring, consolidation, editing, decay.

---

## 10. Azure Integration Readiness

| Azure service | Status | Evidence |
|---|---|---|
| Azure Blob Storage | **NOT IMPLEMENTED** | No `azure-*` packages installed; `raw_s3_uri` column name suggests S3-style origins but holds a local path; no client |
| Azure Database for PostgreSQL | **NOT IMPLEMENTED / NOT CONFIGURED** | `DATABASE_URL` only ever points at SQLite; `psycopg2-binary`/`psycopg`/`asyncpg` are installed globally but unused by this codebase; no Postgres-specific config (the `sqlite`-only pragma guard would silently pass, but nothing else targets Postgres) |
| pgvector | **NOT IMPLEMENTED** | Installed globally, never imported; no Vector column in models |
| Azure AI Search | **NOT IMPLEMENTED** | No SDK, no config |
| Azure OpenAI / other Azure LLM | **NOT IMPLEMENTED** | Ollama only |
| Azure Key Vault | **NOT IMPLEMENTED** | Secrets via env vars/`.env` only |
| Azure auth (Entra ID / managed identity) | **NOT IMPLEMENTED** | No token validation anywhere |
| Any `azure` substring in code | **Zero hits** | grep over backend+ml+frontend |
| CI/CD to Azure | **NOT IMPLEMENTED** | No pipelines |

"Configured but unused": effectively nothing Azure is even configured. The only cloud-adjacent hints are the `raw_s3_uri` column name and `UPLOAD_DIR` naming, both local-disk realities.

**Readiness verdict: 0 of 7 integration classes exist.** The architecture (SQLAlchemy URL, env-config, provider-agnostic LLM call) is *portable* to Azure with moderate effort — nothing Azure-specific is embedded, but nothing exists either.

---

## 11. Security and Privacy Assessment

| Area | Finding | Severity |
|---|---|---|
| Authentication | None on any endpoint. `DEV_AUTH_BYPASS=true` default → login accepts any password and auto-creates unknown emails (`auth.py:33-44`; `config.py:11`; `.env.example:4`) | **Critical** |
| Password hashing | PBKDF2-HMAC-SHA256, 200k iterations, per-user salt — algorithmically fine (`security.py`) | OK |
| Authorization / IDOR | Every route trusts path-parameter `user_id`/`persona_id`; zero ownership checks → full horizontal data access. Delete persona/user/memories unauthenticated | **Critical** |
| Session/tokens/JWT | None — no bearer tokens, cookies, or session store; frontend stores nothing (AppContext only) | **Critical** |
| API keys / secrets in repo | `frontend/.env` contains LAN IP (untracked, but on disk). `storage/data.json` contains pbkdf2 hash of seed creds (`test@mendaly.dev` / `test123`). `backend/.env.example` documents `DEV_AUTH_BYPASS=true`. Hard-coded auto-login with `test123` in `AppContext.js:65-68` | **High** |
| Seed credentials | `test@mendaly.dev`/`test123` seeded on every empty DB (`seed.py:19-20`); documented in README? no — but present in source | High |
| CORS | `allow_origins=["*"]`, no credentials — wide open (`main.py:12-18`) | High |
| Upload handling | No size limit, no content-type/extension allow-list, no AV scan; filename sanitized via `Path(...).name` (good) but any file type accepted; sha256 recorded but never verified on read | High |
| Privacy endpoint | Accepts arbitrary JSON keys (`users.py:34-44`, `payload: dict[str, Any]`) — no schema | Medium |
| PII in logs | No logging framework at all; no request logging; personal data (messages, memories) would only appear in traces via exceptions — print not used, good | Low/OK |
| Data at rest encryption | None — SQLite file and `data.json` plaintext incl. `password_hash` and message bodies | High |
| Data in transit | No TLS in backend; app→API over plain HTTP to a LAN IP | High |
| Data deletion | User delete cascades personas→(messages, memories, sessions, uploads, profile, consent logs) (`users.py:47-56`) — reasonably thorough; upload **files on disk are NOT deleted** (DB rows cascade, `backend/storage/uploads/` files are orphaned) | Medium |
| Password change/reset | Not implemented | Medium |
| Rate limiting | None | Medium |
| Admin endpoints | `/admin/export`, `/admin/import` unauthenticated and destructive | High |
| Git hygiene | No `.gitignore`; `mendaly.db`, `data.json` (hash), `.env` untracked but one `git add -A` from being committed | High |
| `ethics_policy_accepted=True` forced | Signup sets it unconditionally (`auth.py:22`) — consent fiction | Medium |
| Error handling | Bare `except Exception` in LLM path and JSON export hide failures; no user-facing error model | Low |

Security posture is appropriate for a local single-user prototype and completely inappropriate for multi-user/cloud deployment. **No personal data should be entrusted to this build as-is.**

---

## 12. Dependencies

### Declared (backend `requirements.txt`) vs installed/used

| Package | Declared | Installed (global env) | Used by code |
|---|---|---|---|
| fastapi | >=0.118 | 0.140.0 | yes |
| uvicorn[standard] | >=0.34 | 0.51.0 | yes (serve) |
| sqlalchemy | >=2.0.44 | 2.0.50 | yes |
| pydantic | >=2.12 | 2.13.4 | yes |
| python-multipart | >=0.0.20 | 0.0.32 | yes (Form/File) |

No version conflicts among declared deps. No backend manifest for AI/ML/voice/Azure (correct given none are used — the point is they're also absent from the roadmap artifacts).

### Installed globally but unused by this project (selected)
`chromadb 1.5.9`, `pgvector 0.5.0`, `sentence-transformers 5.6.1`, `torch 2.13.0`, `transformers 5.14.1`, `tokenizers`, `safetensors`, `celery 5.6.3` (+ kombu/amqp/billiard), `redis 6.4.0`, `alembic 1.18.4`, `asyncpg 0.31.0`, `psycopg2-binary 2.9.12`, `psycopg 3.3.6`, `supabase 2.32.0` stack (postgrest/realtime/storage3/supabase-auth/functions), `passlib 1.7.4`, `PyJWT`, `python-jose`, `cryptography`, `bcrypt`, `mediapipe 1.0.1`, `opencv(-contrib)-python 5.0.0`, `onnxruntime 1.28.0`, `sounddevice 0.5.6`, `openai`-adjacent HTTP stacks (`httpx 0.28.1`, `requests 2.34.2`), `ipykernel/ipython/jupyter_*`, `matplotlib`, `pandas`, `scikit-learn`, `scipy`, `yfinance`, `praw`, `slowapi`, `limits`, `kubernetes 36.0.3`, `opentelemetry-*`, `pytest 8.4.2`, `ruff`, `mypy`. Also an **editable install `source 0.1.0` at `D:\source\backend`** — a different, unrelated project sharing the same interpreter (dependency-confusion/namespace-collision risk).

Risk: these can mask missing declarations (code might work on this machine and fail on a clean install) and bloat audits. **requirements.txt is the only source of truth and it lists 5 packages — that is accurate, and it is all that's needed to run the scaffold.**

### Frontend `package.json` (declared = installed, `node_modules` present)
expo ~58.0.23, react-native 0.88.1, react 19.3.0, @react-navigation/{native,bottom-tabs,native-stack}, async-storage 2.2.0 (theme only), react-native-svg, screens, safe-area-context, expo-status-bar. **No test runner, no lint, no TypeScript.** No ML/audio deps.

### Notable missing dependencies for the stated product
mulation of: an LLM client or Azure OpenAI SDK, embeddings, vector store, STT (whisper), TTS, background worker (celery/arq/rq), proper auth (pyjwt/passlib), migration tool (alembic config), storage (azure-storage-blob), secrets (azure-keyvault), observability.

---

## 13. Testing Results

Method: copied `backend/` to a scratch dir (`%TEMP%\mendaly-audit`, since removed) and ran `python -m uvicorn app.main:app --port 8123` there — **the real `mendaly.db` / `data.json` were never touched**. The copy seeded from the copied `data.json` (import-on-start), so results reflect the shipped seed. Real-file hash/content drift was avoided by design; the temp copy was deleted afterwards.

| Check | Result |
|---|---|
| Backend starts (uvicorn, /health 200) | **PASS** |
| GET /health | `{"status":"ok"}` |
| POST /auth/login (dev bypass path, test@mendaly.dev/test123) | PASS — 200, `dev_bypass: true` |
| GET /users/{id}/personas | PASS — returns seeded "Ammi" persona |
| GET /users/{id}/memories | PASS — 3 seeded memories |
| GET /personas/{id}/messages | PASS — 7 seeded messages |
| POST /personas/{id}/chat | PASS — returns rule-based "(offline reply)" text (Ollama unreachable) |
| POST /personas/{id}/uploads (multipart via curl.exe) | PASS — upload_id issued, file stored |
| GET /uploads/{id}/status | PASS — `{"status":"uploaded"}` (fake pipeline unchanged until 2 s elapse) |
| POST /uploads/{id}/pause | PASS — `true` |
| GET /uploads/{id}/candidates | PASS — `[]` (placeholders only materialize after 10 s) |
| GET /users/<nonexistent>/personas | PASS — 404 |
| Ollama connectivity (127.0.0.1:11434) | **FAIL** — actively refused; no model available |
| LLM-generated reply e2e | **NOT VERIFIED** — fallback path only |
| RAG retrieval e2e | **NOT VERIFIED / NOT IMPLEMENTED** |
| Audio processing e2e | **NOT IMPLEMENTED** |
| Frontend↔backend HTTP e2e | Code-level wiring verified (all 25 client calls map to existing routes); CORS `*` means it works; not executed in a simulator by this audit |
| Unit/integration/e2e test suites | **DO NOT EXIST** (0 files) |
| Database connectivity | PASS via SQLite (implicit in startup seed/export round-trip) |

**Startup caveat:** boot performs a destructive import-then-reexport of `data.json` and re-seeds if empty; any mutating request re-serializes the whole DB. Test runs on the real files would have rewritten them; hence the scratch-copy approach.

---

## 14. Critical Missing Components

1. **Authentication & authorization** — tokens, ownership checks, and the removal of `DEV_AUTH_BYPASS` defaults.
2. **A running LLM** — Ollama with a pinned model, or Azure OpenAI; plus streaming responses and context-budget management.
3. **Vector retrieval** — embeddings, pgvector/Chroma, similarity search with persona/user metadata filtering; replace keyword scoring.
4. **Real upload ETL** — parsing (text/PDF/audio), Whisper transcription, chunking, LLM fact-extraction, candidate generation; replace the elapsed-seconds fake pipeline and the three placeholder strings.
5. **Memory system mechanics** — importance scoring, consolidation/dedup, editing, decay/forgetting, provenance.
6. **Voice pipeline** — STT, TTS, voice cloning/reference management; persona↔voice binding; audio playback in app.
7. **Async processing** — background worker for upload/extraction/embedding jobs (Celery/RQ/Arq) with status polling backed by DB rows.
8. **Azure foundation** — Postgres+pgvector, Blob Storage, Key Vault, Entra ID if multi-user, CI/CD.
9. **Migrations** — Alembic configured; `create_all` must go.
10. **Tests & CI** — zero coverage today.
11. **Secrets hygiene** — purge committed-capable artifacts (`mendaly.db`, `data.json` with hash, `frontend/.env`), add `.gitignore`, rotate seed creds.
12. **Data-deletion completeness** — upload binaries orphaned on user/persona delete (`uploads/` files not removed).
13. **Export endpoint** — `/users/{id}/export` returns `True` and exports nothing (privacy law relevance).

---

## 15. Technical Debt and Existing Bugs

1. **Destructive JSON import on boot** (`jsonstore.import_store`, called at `main.py:21`): wipes and reloads all tables from `storage/data.json` on every start — any DB-only writes since the last export are lost; concurrent `data.json` is a single corrupt file away from data loss.
2. **Whole-DB JSON dump per mutating request** (`main.py:27-35`): O(DB size) synchronous rewrite; export errors silently swallowed; no file locking → interleaved writes possible; `/admin/import` can be triggered by anyone at any time.
3. **`data.json` contains the password hash** — and it's the same file the importer trusts at boot.
4. **Fake upload pipeline** (`uploads.py:15-34, 37-51`): users are shown "extracting/enhancing/embedding" stages that never happen; candidates are canned strings; `ready_for_training` fires 10 s after upload regardless of file contents.
5. **Silent LLM failure** — `except Exception: return _rule_based_reply(...)` (`persona_engine.py:131-145`): no logging, no metric, no user signal; impossible to distinguish "LLM down" from "LLM answered".
6. **Seed messages in DB lie**: stored persona replies say "(The ML persona engine is not connected yet — this is a placeholder reply.)" — user-visible if history is viewed.
7. **Auto-login with hard-coded credentials** in the shipped app (`AppContext.js:65-68`); falls back to a fake local `guest` user with id `'guest'` that the backend doesn't know — `loadUserData` calls then hit `/users/guest/...` and 404-spam; sign-up bypass also silently auto-provisions accounts on the backend.
8. **`/users/{id}/privacy` accepts arbitrary JSON** (`users.py:34`) — e.g. `{"__proto__": ...}`-style payloads merge straight into the stored settings blob.
9. **`hideDates` regex scrub** (`memories.py:36-43`) is the only data minimization and is trivially bypassable/incomplete (no names, phones, addresses).
10. **No memory edit** — users cannot correct a wrong fact without deleting it (and even delete lacks confirmation of what it is).
11. **Persona delete not exposed in frontend?** — Actually it is exposed (`api.deletePersona`). OK.
12. **Upload files orphaned** on user/persona deletion — disk leak of personal audio/letters (`users.py:47-56` never touches `UPLOAD_DIR`).
13. **`get_or_create_session`** (`chat.py:15-26`) reuses the *latest* session forever; sessions never close/rotate; history pull crosses sessions (loads persona's last 8 messages regardless of session).
14. **Timezone-naive SQLite datetimes** — serializers patch tzinfo, `current_stage` patches too; consistent workaround, but fragile (two different patches in two files).
15. **`Message.sender` values** ('user' / 'persona_ai') are magic strings; no enum; frontend `sender === 'user'` checks depend on it.
16. **No `.gitignore`** — one careless `git add -A` commits the DB + password hash + LAN env config.
17. **Alembic installed but no migrations**; schema drift will be invisible until production breaks.
18. **Encoding artifact** — em-dashes render as `�` in Windows console; cosmetic.
19. **CORS `*` with no auth** — any website can drive the API (CSRF-equivalent for unauthenticated writes).
20. **Unused `PrivacyPrefs` schema; unused global deps; unrelated `source` editable install** — environment hygiene.

---

## 16. Recommended Backend Architecture

Preserve what works (FastAPI + SQLAlchemy + Expo app + the domain model). Do **not** rewrite. Concretely:

```
Expo app (keep, add auth token storage via AsyncStorage + auth context rewrite)
        │  HTTPS + Bearer JWT
        ▼
FastAPI (keep) ── routers thin; services layer added for:
   auth (JWT, refresh, password reset)  ·  personas  ·  memories
   chat  ·  uploads  ·  voice  ·  admin
        │
        ├── PostgreSQL on Azure Database for PostgreSQL + pgvector extension
        │     (migrate from SQLite via Alembic; keep models as-is; add Vector column
        │      on a new memory_embeddings table: memory_id, persona_id, user_id, embedding vector, metadata jsonb)
        ├── Azure Blob Storage (uploads/audio; store blob key in raw_memory_uploads.raw_s3_uri)
        ├── Azure OpenAI (chat, e.g. gpt-4o-mini) — keep Ollama as local dev provider behind the same interface
        ├── Azure Key Vault (client secret, DB creds, storage keys)
        ├── Redis (queue broker) or Azure Storage Queue
        └── Worker (Celery or Arq): ingest → transcribe (Whisper) → chunk → embed
             → extract facts (LLM JSON mode) → importance score → store → mark ready
```

Design decisions (justify each against the existing code):

- **Keep FastAPI + SQLAlchemy**: the layering already exists; async FastAPI + sync SQLAlchemy is acceptable at this scale; move chat LLM call off the request path only if latency demands.
- **Postgres+pgvector over Chroma**: single datastore, transactional consistency with memories, free HNSW; the `persona_id` metadata filter maps directly to a SQL `WHERE`. Chroma remains a fine alternative but adds a second store to operate. Azure AI Search is the enterprise upgrade path (vector + keyword + semantic) if pgvector retrieval quality proves insufficient.
- **Azure OpenAI for production, Ollama for dev**: hide behind a `chat_completion()` facade in `persona_engine.py` with `LLM_PROVIDER` env switch; keep the offline rule-based fallback as last-resort with an explicit `is_fallback` flag surfaced to the client.
- **Celery+Redis** (both already in the global env — but *declare them*) or **Arq/RQ**; tasks: `ingest_upload`, `embed_memories`, `extract_candidates`. Status polled via existing `/uploads/{id}/status` (now backed by real task state, not elapsed seconds).
- **Auth**: PyJWT bearer access tokens (15 min) + rotating refresh tokens in AsyncStorage; dependency `get_current_user()` injected into every route; ownership checks (`persona.user_id == current_user.id`) enforced centrally; `DEV_AUTH_BYPASS` deleted.
- **Memory model**: add `importance_score float`, `last_accessed_at`, `access_count`, `superseded_by` to `enhanced_text_memories`; consolidation = periodic Celery beat job merging near-duplicate vectors (cosine > threshold) with provenance preserved; user-facing edit/delete (PATCH/DELETE) added.
- **Deletion completeness**: user/persona delete also removes blobs (`storage.delete_blob`) and vector rows.
- **Config**: `pydantic-settings` (already installed globally), no `os.getenv` scattered; secrets from Key Vault in Azure, `.env` locally.
- **Migrations**: Alembic, baseline revision = current schema.
- **Testing**: pytest + httpx AsyncClient/TestClient against a throwaway SQLite file; contract tests for frontend↔backend paths; CI (GitHub Actions) run lint+typecheck+tests. Optional: Playwright/maestro e2e on the Expo app.
- **Observability**: structured logging (no message bodies — log IDs only), OpenTelemetry to Azure Monitor.

---

## 17. Prioritized Implementation Roadmap

**Phase 0 — Stop the bleeding (repo hygiene, no behavior change).** Add `.gitignore`; remove `mendaly.db`, `storage/data.json` (contains hash), `frontend/.env` from future commits (they are untracked — simply never add them; purge if ever committed); rotate seed creds; declare empty dev creds in `.env.example`; delete `/admin/*` or gate behind an admin claim; make `DEV_AUTH_BYPASS` default **false**. *Preserves all working code.*

**Phase 1 — Real auth & authorization.** JWT access/refresh, `get_current_user` dependency, ownership checks on all routers, remove auto-provision, add password change/reset, remove hard-coded frontend test creds (use a first-run setup screen), proper sign-up ethics consent (explicit checkbox, no forced `True`).

**Phase 2 — Datastore & migrations.** Alembic baseline; introduce `pgvector` via Docker locally (`ankane/pgvector`), `memory_embeddings` table; storage interface `BlobStore` with local-disk implementation for dev; deletion completeness for uploads.

**Phase 3 — RAG & LLM.** Embedding model (`sentence-transformers` all-MiniLM-L6-v2 locally or `text-embedding-3-small` on Azure OpenAI); chunking; real candidate extraction via LLM JSON mode; replace keyword retrieval in `retrieve_memories` with vector top-k + persona filter; keep lexical as fallback; streaming via SSE/WebSocket; prompt budget by tokens; `LLM_PROVIDER` switch; Azure OpenAI when subscription exists.

**Phase 4 — Real ingest ETL + async.** Celery/Arq worker; pipeline: store blob → sha256 → status=queued → parse (txt/pdf via pymupdf — installed) → Whisper STT (audio; `faster-whisper` small/base) → chunk → embed → LLM extract facts w/ importance → write candidates → status=ready. Frontend polling already works; wire progress to real task state.

**Phase 5 — Adaptive memory.** Importance scoring (LLM-rated + recency/frequency), consolidation job, decay, user edit (PATCH `/memories/{id}`), forgetting (hard delete already exists), relationship/vocabulary learning from approved history (profile field refresher with consent).

**Phase 6 — Voice.** Consent flow hardening (voice consent gates everything); STT in chat (push-to-talk → faster-whisper); TTS replies (Azure TTS / Piper locally) tied to persona; voice cloning only after legal review + explicit own-voice consent (RVC/openvoice-class tooling); audio streaming to app; persona↔voice binding; `is_voice_enabled` becomes real.

**Phase 7 — Azure production.** Postgres Flexible Server + pgvector; Blob Storage; Key Vault; App Service/Container Apps + managed identity; Application Gateway/TLS; Azure Monitor; CI/CD (build, test, migrate, deploy); backup/PITR; data residency review for voice data.

**Phase 8 — Quality gate.** Test pyramid (unit/integration/api e2e), coverage floor, load smoke; threat model re-check; privacy policy & data-export endpoint implementation (`/users/{id}/export` made real — JSON dump of user's rows + blob list); GDPR-style delete verification end-to-end.

## 18. Estimated Complexity of Each Phase

| Phase | Complexity | Indicative effort (1 senior eng) | Main risk |
|---|---|---|---|
| 0 Repo hygiene & config | **Low** | 0.5–1 day | Accidental commit of secrets before cleanup |
| 1 Auth + authorization | **Medium** | 3–6 days (incl. frontend token flow) | Migrating existing sessions; IDOR regression |
| 2 Migrations + Postgres + pgvector + Blob abstraction | **Medium** | 3–5 days | SQLite→PG data migration of existing DB |
| 3 RAG + LLM (streaming, Azure OpenAI/Ollama facade) | **High** | 1–2 weeks | Retrieval quality tuning; prompt budget |
| 4 Async ETL + Whisper ingest | **High** | 1–2 weeks | Queue reliability; large-file handling; parse edge cases |
| 5 Adaptive memory (scoring/consolidation/edit) | **High** | 1–2 weeks | Extraction hallucination; user trust in auto-memories |
| 6 Voice (STT + TTS + cloning/consent) | **Very High** | 3–6 weeks | Cloning ethics/legal; latency; mobile audio UX |
| 7 Azure productionization | **Medium–High** | 1–2 weeks | Managed identity/Key Vault wiring; cost control |
| 8 Tests, CI, compliance endpoints | **Medium** | 1 week | Legacy fake pipeline removal touching frontend |

Total to a credible beta: roughly **8–12 weeks** single senior full-stack + part-time PM/legal for voice consent; phases 1–4 are the critical path and are prerequisites for any external user testing.

---

## Status Roll-up

| Area | Verdict |
|---|---|
| Backend framework & startup | IMPLEMENTED AND VERIFIED |
| CRUD APIs (auth/personas/memories/uploads/chat) | IMPLEMENTED AND VERIFIED |
| LLM reply path | PARTIALLY IMPLEMENTED; BLOCKED locally (Ollama absent) — fallback-only in practice |
| RAG / vector search | PARTIALLY IMPLEMENTED (Mem0+Chroma wired, persona-scoped, keyword fallback; unverified until Ollama runs) — see §19 |
| Memory learning/adaptivity/consolidation | NOT IMPLEMENTED (consent-gated store only) |
| Voice/audio/STT/TTS/cloning | STT IMPLEMENTED AND VERIFIED; TTS IMPLEMENTED BUT UNVERIFIED (stub-verified; see §21); cloning never actually run; frontend voice flow wired (§22); voice replies persist metadata + status poll endpoint (§24) |
| AuthN/AuthZ / user isolation | IMPLEMENTED AND VERIFIED (JWT + ownership scoping) — see §20 |
| Azure integration | PARTIALLY IMPLEMENTED — Blob storage backend (unit-tested with mocked SDK), Dockerfiles + compose, DEPLOY.md; **nothing deployed** (no Azure account/GPU here); PostgreSQL + pgvector is design-only (`MIGRATION_PLAN.md`) — see §25 |
| Async workers / upload ETL | PARTIALLY IMPLEMENTED — real BackgroundTasks job with transcribe+extract (§20); no queue/worker infrastructure yet |
| DB schema (multi-user, multi-persona) | IMPLEMENTED AND VERIFIED |
| Migrations | PARTIALLY IMPLEMENTED (one manual, idempotent sqlite script for voice columns; `backend/scripts/migrate_001_voice_columns.py`) - no framework |
| Frontend↔backend wiring | IMPLEMENTED BUT UNVERIFIED (code wiring checked; not executed in a device) |
| Tests / CI | Unit/integration tests IMPLEMENTED AND VERIFIED (84 passed); no CI pipeline yet |
| Data at rest/in transit encryption | NOT IMPLEMENTED |

**Do not ship, demo to external users, or load personal data into this build.** The preservation principle holds: the FastAPI app, SQLAlchemy models, Pydantic schemas, and Expo screens are sound scaffolding for the roadmap above — none of it needs discarding; it needs securing, and then the eleven missing components in §14 bolted on in the order of §17.

---

## 19. ML Status (2026-11-19)

Scope of this phase: LLM service + Mem0/Chroma memory layer only. Auth, voice, STT/TTS, upload ETL, and the frontend were not touched here.

**What was built**

| Component | Location | Status |
|---|---|---|
| LLM service (Ollama, `generate()` + optional `generate_stream()`) | `backend/app/services/llm.py` | IMPLEMENTED BUT UNVERIFIED (unit-tested with HTTP mocked; no Ollama binary on this machine) |
| Memory service (Mem0 + Chroma, persona-scoped) | `backend/app/services/memory.py` | IMPLEMENTED BUT UNVERIFIED (unit-tested with Mem0 mocked; integration path untested — Ollama absent) |
| Chat wiring (search → LLM → reply, background memory add) | `backend/app/routers/chat.py`, `backend/app/persona_engine.py` | IMPLEMENTED AND VERIFIED (offline-fallback path exercised end-to-end) |
| One-off SQLite→Mem0 backfill | `backend/scripts/backfill_memories.py` | IMPLEMENTED BUT UNVERIFIED (requires Ollama; run manually, not auto-run) |
| Keyword memory scoring kept as fallback | `backend/app/services/memory.py` (`_sqlite_fallback_search`) | IMPLEMENTED AND VERIFIED (via tests) |

Details:

- LLM: `generate(system_prompt, memories, history, user_message) -> str`; model/base URL/timeout from env (`OLLAMA_MODEL` default `qwen3:4b`, `OLLAMA_BASE_URL`, `OLLAMA_TIMEOUT`). System prompt built from persona fields (name, relationship, core prompt, speaking style, tone/formality/humour/memory depth, traits, language mix, avoid-topics) in `persona_engine.py`. Memories are injected into the system message. Streaming is available via `generate_stream()` but the default path remains non-streaming.
- Fallback: if Ollama is unreachable/empty, `llm.generate` raises `LLMUnavailableError`; `persona_engine.generate_reply` logs a warning and returns the previous rule-based reply. No crash; no silent success.
- Mem0: open-source, self-hosted, Chroma persisted at `CHROMA_PATH` (default `backend/storage/chroma`), `history_db_path` at `MEM0_HISTORY_PATH`. Mem0's LLM = `MEM0_LLM_MODEL` (default `qwen3:4b`), embedder = `MEM0_EMBEDDER_MODEL` (default `nomic-embed-text`, `embedding_dims=768`). Every call scoped by `persona_id` passed as Mem0 `user_id`. If Mem0 init fails (e.g. Ollama not running — its embedder pings Ollama at construction), the service falls back to keyword scoring over approved SQLite memories.
- SQLite rows keep working: `search()` falls back to the old keyword algorithm (and to approved SQLite rows when Mem0 returns no results). Chroma/Mem0 store separate from SQLite; no schema changes, no migrations.
- Tests: `backend/tests/test_llm.py`, `test_memory.py`, `test_chat_wiring.py` — all mocked; `tests/test_ollama_integration.py` skipped unless `MENDALY_RUN_OLLAMA_TESTS=1`. **18 unit tests pass, 2 skipped.**
- Requirements pinned: `mem0ai==2.2.1`, `chromadb==1.5.9`, `ollama==0.6.3`, `pytest==8.4.2`.
- Not done (out of scope): real extraction/importance scoring, the upload ETL, voice, Azure. **No LLM-generated token has yet been served** — requires `ollama pull qwen3:4b && ollama pull nomic-embed-text`.

**To run for real:** `ollama pull qwen3:4b` · `ollama pull nomic-embed-text` · `python scripts/backfill_memories.py` (once, loads approved SQLite memories into Mem0) · set `JWT_SECRET` · start backend.

---

## 20. STT and Pipeline Status (2026-11-19)

Scope: speech-to-text + real upload processing job only. Auth, TTS/voice cloning, and the frontend were not touched.

**What was built**

| Component | Location | Status |
|---|---|---|
| STT service (faster-whisper, CPU/int8 default, 16kHz mono via ffmpeg) | `backend/app/services/stt.py` | IMPLEMENTED BUT UNVERIFIED on this machine (ffmpeg missing here; model not downloaded) |
| Real ingest job (queued → transcribing → extracting → ready/failed) | `backend/app/services/ingest.py` | IMPLEMENTED AND VERIFIED (mocked-STT unit tests; failure path verified end-to-end) |
| Upload route: format/size/duration limits, background job, real statuses | `backend/app/routers/uploads.py` | IMPLEMENTED AND VERIFIED |
| ffmpeg startup check (clear `logger.error`, not a crash) | `backend/app/main.py` + `stt.ffmpeg_available()` | IMPLEMENTED AND VERIFIED |
| Approve → Mem0 (`memory.add`) + optional `options.discard_rest` | `backend/app/routers/memories.py` | IMPLEMENTED AND VERIFIED (mocked Mem0) |
| Tests: `tests/test_stt.py`, `test_ingest.py`, `test_stt_integration.py` | | **19 new tests; 65 passed total, 3 integration skipped (re-verified 2026-11-19)** |

Details:

- faster-whisper `small` on CPU + int8 (`STT_MODEL`, `STT_DEVICE`, `STT_COMPUTE_TYPE`), `STT_LANGUAGE` empty = auto-detect (hi/en/Hinglish), `beam_size=5`. Audio is converted to 16 kHz mono via the ffmpeg CLI before transcription; temp WAVs are deleted afterwards (verified by test).
- Statuses stored in the existing `raw_memory_uploads.status` column — **no SQLite schema changes, no migrations**. No new tables/columns were needed. `error_message` records the failing stage and reason.
- Chunking (`INGEST_CHUNK_CHARS=2000`, max `INGEST_MAX_CHUNKS=12`) → `llm.generate` JSON-mode extraction → candidates stored **unapproved** (`approved_for_llm_training=False`) for user approval. LLM unreachable ⇒ job fails cleanly at `extracting`.
- Text files (`.txt`, `.md`) skip STT and go through extraction directly. **Deviation from spec flagged:** the spec's allowed list (wav,mp3,m4a,ogg,webm) was extended with `txt,md`, otherwise text uploads would have no valid file path. Everything else is rejected (415).
- Duration limit enforced at upload via ffprobe (413) when available; always re-checked in the job from the converted 16 kHz WAV (job fails with clear message when ffprobe is absent).
- `/uploads/{id}/status` shape unchanged; the fake elapsed-seconds stage machine and the three canned "Candidate memory #N" placeholders are gone.
- `/pause` kept for API stability but **cannot stop a running job** (documented limitation).
- Frontend note: the app currently always sends `file: null` — with no file attached the job marks the upload `ready` with 0 candidates (by design). Real audio upload requires the file picker work later (frontend untouched per scope).
- **ffmpeg is not installed on this machine** — install it (e.g. `winget install Gyan.FFmpeg`) or set `FFMPEG_PATH`/`FFPROBE_PATH`. Startup logs a clear error; audio jobs fail at `transcribing` with a precise message; text uploads and tests are unaffected.
- Env vars added: `STT_MODEL`, `STT_DEVICE`, `STT_COMPUTE_TYPE`, `STT_LANGUAGE`, `FFMPEG_PATH`, `FFPROBE_PATH`, `UPLOAD_MAX_BYTES`, `UPLOAD_MAX_DURATION_SECONDS`, `ALLOWED_UPLOAD_EXTENSIONS`, `INGEST_CHUNK_CHARS`, `INGEST_MAX_CHUNKS`, `INGEST_CANDIDATES_PER_CHUNK` (all with defaults; see `.env.example`).
- Model download: first real run downloads `small` (~460 MB) from Hugging Face (or set `STT_MODEL=tiny`).
- Contract changes: none (response shapes identical). Behavioral changes: status values are now real job states; candidates endpoint now returns LLM-extracted (not canned) candidates; approving candidates now also writes them to Mem0.
- Pinned: `faster-whisper==1.2.1` (pulls `ctranslate2==4.9.0`, `av==19.0.2`). All of `requirements.txt` is now pinned with `==` (fastapi==0.165.0, uvicorn[standard]==0.54.0, sqlalchemy==2.1.9, pydantic==2.14.4, python-multipart==0.0.34, mem0ai==2.2.1, chromadb==1.5.9, ollama==0.6.3, faster-whisper==1.2.1, httpx==0.28.1, PyJWT==2.15.1, pytest==8.4.2); the full set resolves on Python 3.14 and the suite passes against it.

---

## 21. TTS and Voice Cloning Status (2026-11-19)

Scope: text-to-speech with voice cloning, as a **separate GPU service**. Auth, the upload/STT pipeline, and the frontend were not touched. No SQLite schema changes.

**Architecture:** backend never runs TTS itself — it calls `tts_server/` (its own folder, requirements and README, not imported by the backend) over HTTP. The dev laptop's 4 GB RTX 2050 is untouched.

**What was built**

| Component | Location | Status |
|---|---|---|
| TTS client interface `speak(text, reference_audio_path, language=None) -> (bytes, format)` | `backend/app/services/tts.py` | IMPLEMENTED AND VERIFIED (stub path E2E) |
| Standalone GPU TTS server (FastAPI, bearer token, `/synthesize` + `/health`) | `tts_server/app/main.py` | IMPLEMENTED BUT UNVERIFIED (mock engine only) |
| Swap-point voice engine (transformers / omni_proxy / mock) | `tts_server/app/engine.py` | IMPLEMENTED BUT UNVERIFIED on GPU (code transcribed from official HF card; **never executed on GPU**) |
| Consent + ownership enforced server-side | `backend/app/deps.py:require_persona_voice_access` | IMPLEMENTED AND VERIFIED |
| Reference audio constrained to files the user uploaded for that persona | `deps.find_reference_audio` | IMPLEMENTED AND VERIFIED |
| Chat voice replies (flag on request, async synthesis, pollable audio URL) | `backend/app/routers/chat.py` | IMPLEMENTED AND VERIFIED (stub) |
| Storage interface (local disk now; Azure Blob later) | `backend/app/services/storage.py` | IMPLEMENTED AND VERIFIED |
| Voice-enable endpoint (`POST /personas/{id}/voice`) | `backend/app/routers/personas.py` | IMPLEMENTED AND VERIFIED |
| Audio poll endpoint (`GET /personas/{id}/messages/{message_id}/audio`) | `backend/app/routers/chat.py` | IMPLEMENTED AND VERIFIED |
| Tests: `tests/test_tts.py` (backend), `tts_server/tests/test_server.py` | | **15 tests; 65 passed backend, 6 passed tts_server** |

**MOSS-TTS choice (verified against official sources, Nov 2026):** for 16-24 GB VMs with Hindi support → **MOSS-TTS-Local-Transformer-v1.5** (Qwen3-4B backbone + ~2B codec ≈ 12 GB; 31 languages incl. hi/en; native streaming; via vLLM-Omni/SGLang-Omni, `omni_proxy` engine). Alternatives documented in `tts_server/README.md`: MOSS-TTS-v1.5 8B (official H100 80 GB recipe; not for 16-24 GB except via unverified GGUF `low_memory` staged loading), MOSS-TTS-Realtime 1.7B (official A10G 24 GB recipe, ~180 ms TTFB; **Hindi support unverified**).

**Consent model (both required, enforced server-side):** persona-level `Persona.is_voice_enabled` (settable via new `POST /personas/{id}/voice {enabled: bool}`) **and** user-level `ConsentSetting.voice` (existing consent PUT; the frontend's "Needed for voice personas" toggle) **and** ownership (404 otherwise) **and** an uploaded audio file for that persona (else 404 — never an arbitrary client-supplied path).

**Chat integration (contract additions, existing behavior unchanged):** `ChatRequest.voice: bool = False` (optional). When `voice: true`: consent gate runs **before** text generation (hard 403/404 on refusal); text reply is returned immediately as usual; audio synthesis runs in BackgroundTasks; response gains `"voice": {"status": "processing", "audio_url": "/personas/{id}/messages/{mid}/audio"}`. Poll the URL: `202 processing` → `200 audio/wav` (ready) or `503 failed` (with reason). If TTS is disabled/fails: text reply still returned normally, `"voice": {"status": "unavailable"|"processing"}` respectively. No schema changes — audio + a tiny `.status` sidecar are stored under `AUDIO_STORAGE_DIR` (default `backend/storage/audio/`).

**Env vars:** `TTS_BACKEND` (`stub` default / `remote` / `disabled`), `TTS_SERVICE_URL`, `TTS_SERVICE_TOKEN`, `TTS_TIMEOUT`, `STORAGE_BACKEND` (`local`), `AUDIO_STORAGE_DIR`. tts_server: `TTS_SERVICE_TOKEN`, `TTS_ENGINE` (`transformers`/`omni_proxy`/`mock`), `TTS_MODEL_ID`, `TTS_DEVICE`, `TTS_DTYPE`, `OMNI_BASE_URL`, `OMNI_MODEL`, `OMNI_REF_TEXT`, `OMNI_TIMEOUT`, `MAX_TEXT_CHARS`, `MAX_REFERENCE_BYTES`, `ENV` (production requires `TTS_SERVICE_TOKEN`).

**Could not verify:** nothing TTS-model-related was executed — no GPU was available. The `transformers` engine is a verbatim transcription of the official MOSS-TTS-v1.5 quick start; the `omni_proxy` payload shape comes from the official vLLM-Omni recipe; the Local-Transformer-v1.5 exact serving checkpoint name and `ref_text` requirement are per official docs but not run here. Run `python scripts/tts_eval.py --reference ref.wav` on the rented VM first and judge by ear (Hindi/English/Hinglish sentence set included).

**Known limitations:** audio poll returns `202` until background synthesis finishes; there is no job table (by design — no schema changes), so a crash mid-synthesis leaves a stale `.status` = `processing` until retry; `.status` files must be cleaned periodically; `/personas/{id}/voice` enablement is not yet wired into the frontend.

The old roll-up voice row **"Voice/audio/STT/TTS/cloning | NOT IMPLEMENTED"** should now read: STT+LLM done, TTS implemented BUT UNVERIFIED — no real cloned voice has been heard anywhere yet.

---

## 22. Frontend Status (2026-11-19)

Scope: frontend wiring only. Backend behavior was not changed; no backend files touched. The app is an **Expo SDK 58 / React Native 0.88.1** project (JavaScript).

**What was built**

| Area | Location | Status |
|---|---|---|
| JWT session in `expo-secure-store`; auto-restore on boot; 401 → login | `src/api/index.js`, `src/context/AppContext.js` | IMPLEMENTED BUT UNVERIFIED on device (bundle compiles; SecureStore untestable here) |
| 401 anywhere in API layer → app resets to login stack | `api/index.js` + `setUnauthorizedHandler` + `AppContext.resetSession` | IMPLEMENTED BUT UNVERIFIED |
| Real file picking (text: .txt/.md; audio: wav/mp3/m4a/ogg/webm) via expo-document-picker | `src/screens/AddMemoryScreens.jsx` | IMPLEMENTED BUT UNVERIFIED on device |
| In-app recording via **expo-audio** (SDK 58-correct; expo-av is deprecated/removed) | `AddMemoryScreens.jsx:RecordingPanel` | IMPLEMENTED BUT UNVERIFIED on device |
| Upload → poll real job statuses (queued/transcribing/extracting/ready/failed) with error message and 413/415-specific titles | `AddMemoryScreens.jsx:ProcessingScreen` | IMPLEMENTED BUT UNVERIFIED on device |
| Memory review: approve/reject each; approved→Mem0 (backend), rejected discarded via `discard_rest` | `AddMemoryScreens.jsx:MemoryReviewScreen` | IMPLEMENTED AND VERIFIED (backend side verified; UI not run) |
| Voice consent screen (placeholder copy constant in `src/constants/voiceConsent.js`) + `POST /personas/{id}/voice` | `src/screens/VoiceConsentScreen.jsx` | IMPLEMENTED BUT UNVERIFIED on device |
| Chat: text replies instant; if voice enabled, per-message voice bubble polls audio endpoint → play button; processing/failed/unavailable handled without blocking text | `src/screens/PersonaChatScreen.jsx` | IMPLEMENTED BUT UNVERIFIED on device |
| Config: `EXPO_PUBLIC_API_URL` env (no hardcoded IPs); request/401/error handling centralized | `src/api/index.js` | IMPLEMENTED AND VERIFIED (compile) |

**Packages added (SDK-58 matched via `npx expo install`):** `expo-audio ~58.0.12`, `expo-document-picker ~58.0.5`, `expo-secure-store ~58.0.3`. `app.json` gained the `expo-audio` and `expo-secure-store` config plugins.

**Explicitly not done / removed:** the hard-coded auto-login with `test123` is gone; guest fallback is gone (app now opens to Login when no session). Video ingestion tile removed (backend rejects mp4, 415). `frontend/src/screens/index.js` is dead/stale (references non-existent screens; unused — nothing imports it) and was left untouched.

**Testing vs manual:** `npx expo export --platform android` bundles cleanly (915 modules) — all imports/JSX are valid. **Nothing was run on a device or emulator.** Manual test checklist: install APK → login → record voice → upload .txt → poll to ready → review/approve → confirm in persona memory → enable voice (consent screen + Consent settings toggle) → chat with voice=true → play button appears → 401 path after token expiry → 413/415 messages on oversized/unsupported files.

**Backend gaps found (not patched, per scope):**
1. **No `GET /users/{id}/consent`** — app cannot read current consent prefs; the voice screen directs users to Consent settings rather than knowing whether user-level voice consent is on.
2. **Message voice metadata is not persisted server-side** — after a chat reload, voice replies lose their play button (backend returns no audio URL/status on `listMessages`). Audio is stored at `audio/{message_id}.wav`; a `GET /messages/{id}`-level attachment or a media field on message payloads would fix it.
3. **No refresh tokens** — 60-minute access token ⇒ frequent re-login; a refresh endpoint would be needed for sane mobile UX.
4. **No `/users/me`** — session restore stores the user profile in SecureStore; profile edits elsewhere would leave it stale.
5. **`ChatRequest.text` has no max length.**
6. **Audio poll endpoint doubles as file download** — no lightweight HEAD/status endpoint; the frontend must fetch the file to check status (small files; harmless).
7. `options.discard_rest` semantics only discard pending candidates of uploads touched by that approval — semantics worth documenting server-side.

**Not claimed:** any on-device behavior. Everything is compile-verified and code-reviewed only.

---

## 23. Security Status (2026-11-19)

Scope: authN/authZ, ownership, data-leak hygiene, repo hygiene. LLM/RAG/upload-ETL/voice code logic unchanged.

Scope: authN/authZ, ownership, data-leak hygiene, repo hygiene. LLM/RAG/upload-ETL/voice code logic unchanged.

**What changed**

| Item | Status |
|---|---|
| JWT auth (HS256, access token, 60 min default via `JWT_EXPIRE_MINUTES`) on every route except `/health`, `/auth/signup`, `/auth/login` | IMPLEMENTED AND VERIFIED |
| `get_current_user` dependency (`backend/app/deps.py:get_current_user`) | IMPLEMENTED AND VERIFIED |
| `get_owned_persona_or_404` shared ownership helper (404, never 403, on foreign access) | IMPLEMENTED AND VERIFIED |
| All personas/memories/uploads/chat queries scoped to current user | IMPLEMENTED AND VERIFIED |
| `DEV_AUTH_BYPASS` removed entirely (no auto-provisioning; real password check always runs) | IMPLEMENTED AND VERIFIED |
| JWT secret from `JWT_SECRET` env var; startup **RuntimeError** if missing when `ENV=production`; ephemeral dev secret + warning otherwise | IMPLEMENTED AND VERIFIED (see §13 prod-fail test) |
| `storage/data.json` mirror removed (no more password hashes written); `jsonstore.py` deleted; `/admin/export` and `/admin/import` (unauthenticated, destructive) removed | IMPLEMENTED AND VERIFIED |
| Account deletion now also removes upload binaries from disk | IMPLEMENTED BUT UNVERIFIED (code-reviewed; not executed destructively) |
| `.gitignore` (db, data.json, uploads/, chroma/, .env, venv, node_modules, Expo artifacts); `.env.example` rewritten | IMPLEMENTED AND VERIFIED |
| `PyJWT==2.15.1` added | IMPLEMENTED AND VERIFIED |
| Tests: `backend/tests/test_security.py` — 401s on all protected routes, cross-user 404 matrix (16 cases), happy path, wrong password, invalid token, no `password_hash` in responses | IMPLEMENTED AND VERIFIED — **23 tests pass** |

Security notes:

- Responses never include `password_hash` (serializers expose only id/email/full_name/persona fields).
- Signup/login responses now also include `access_token`, `token_type: "bearer"`, `expires_in`.
- **The on-disk `backend/storage/data.json` still contains the pbkdf2 hash of the seed user** (test@mendaly.dev/test123). It is untracked and now unused; recommend deleting it manually — it was left untouched deliberately.
- Seed still creates test@mendaly.dev/test123 on empty DB — dev credential; fine for local dev only, never for production.
- CORS is still `*` with no credentials, and no rate limiting exists; both flagged in §11 remain open.
- Frontend contract changes required — see the "Frontend changes needed" list in the task deliverable (send `Authorization: Bearer <token>`; login/signup responses gained `access_token`; `DEV_AUTH_BYPASS` gone; `/admin/*` removed; `data.json` mirror removed; token expiry 401s must be handled in-app).

**Status labels refreshed:** AuthN/AuthZ / user isolation: IMPLEMENTED AND VERIFIED (was NOT IMPLEMENTED). Tests / CI: unit/integration tests IMPLEMENTED AND VERIFIED (no CI pipeline yet). Migrations: still NOT IMPLEMENTED. LLM reply path: unchanged (fallback-only until Ollama is installed).

---

## 24. Frontend-Contract Gaps Closed (2026-11-19)

Scope: backend-only fixes for the gaps found by the frontend phase (§22). No frontend files, ML services, TTS internals, or the on-disk `mendaly.db` were touched.

**What was built**

| Component | Location | Status |
|---|---|---|
| `GET /users/me` — current user profile | `backend/app/routers/users.py`, `serializers.user_out` | IMPLEMENTED AND VERIFIED |
| `GET /personas/{persona_id}/voice` — voice-consent state read (owner-only, 404 for foreign) | `backend/app/routers/personas.py` | IMPLEMENTED AND VERIFIED |
| `CHAT_MAX_MESSAGE_CHARS` env var; 413 with readable message when exceeded | `backend/app/config.py`, `routers/chat.py` | IMPLEMENTED AND VERIFIED |
| Voice message metadata persisted on `mendly_messages` (`voice_requested`, `voice_status`, `voice_audio_key`) | `backend/app/models.py`, `routers/chat.py` | IMPLEMENTED AND VERIFIED (unit/API tests; **real `mendaly.db` NOT migrated — see migration note**) |
| `GET /personas/{persona_id}/messages/{message_id}/audio/status` — status only, no file body; existing audio endpoint unchanged | `backend/app/routers/chat.py` | IMPLEMENTED AND VERIFIED |
| List messages now carries voice metadata (`voice` object per message) | `backend/app/serializers.py:message_out` | IMPLEMENTED AND VERIFIED |
| Manual one-off migration script (idempotent, prints steps, defaults to `DATABASE_URL`) | `backend/scripts/migrate_001_voice_columns.py` | VERIFIED ON A THROWAWAY SQLITE COPY ONLY — never run against `mendaly.db` |
| Tests: `backend/tests/test_frontend_contract.py` | | **19 new tests; 84 passed total, 3 integration skipped** |

**New endpoints and exact response shapes (all additions; nothing removed or narrowed)**

- `GET /users/me` → `200 {"user_id": str, "email": str, "full_name": str, "ethics_policy_accepted": bool, "created_at": iso|null}`. No `password_hash` or other sensitive fields. `401` without a valid token.
- `GET /personas/{persona_id}/voice` → `200 {"persona_id": str, "is_voice_enabled": bool, "consent_verified": bool, "user_voice_consent": bool, "voice_reply_allowed": bool}`. Owner-only; `404` (never 403) for personas owned by someone else, `401` unauthenticated.
- `POST /personas/{persona_id}/chat` with text longer than `CHAT_MAX_MESSAGE_CHARS` (default `2000`) → `413 {"detail": "Message text is too long (N characters). The limit is M characters (set CHAT_MAX_MESSAGE_CHARS to change)."}`. No message row is written; existing 200-shape unchanged otherwise.
- `GET /personas/{persona_id}/messages/{message_id}/audio/status` → `200 {"message_id": str, "status": "not_requested"|"processing"|"ready"|"failed"|"unavailable", "format"?: str, "error"?: str}` (`format` only with `ready`; `error` only with `failed`). Never returns a file body. `404` for foreign/missing persona or message; `401` unauthenticated.
- **Additions to existing payloads:** `message_out` (used by `GET /personas/{persona_id}/messages`) gained a `voice` object per message: `{"requested": bool, "status": str|null, "audio_url": str|null}`. `audio_url` is the existing audio endpoint path, present whenever a voice reply was requested. No other shapes changed. `POST /chat` voice response, `/auth/*`, upload/memory payloads: unchanged.

**Behavioral notes**

- Voice flow: `POST /chat` with `voice:true` sets `voice_requested=true` and `voice_status="processing"` on the AI message row; the background synthesis job flips the column to `ready`/`failed` (in addition to the pre-existing `audio/{message_id}.status` sidecar, still the source of truth for the file download). If `TTS_BACKEND=disabled`, `voice_status="unavailable"` is persisted — previously the frontend polled forever for an audio file that never comes.
- `voice_audio_key` is `audio/{message_id}.wav` (same deterministic key the audio route already used).
- The audio download route (`GET .../audio`) is byte-for-byte unchanged; the new status route never touches file bytes.
- **Migration note (manual step required for the dev DB):** fresh databases (all tests) get the columns via `create_all`. The on-disk `backend/mendaly.db` does **not** have them; run `python scripts/migrate_001_voice_columns.py` once (it is idempotent) before starting the app against it, or every message query will fail with `no such column`. Existing rows become `voice_requested=0, voice_status=NULL`.

**Ownership checks (all verified in tests):** user A cannot read user B's voice-consent state or audio status (both `404`); `GET /users/me` is strictly self-scoped; audio status 404s for missing messages; 401s on all new routes without a token.

**Deviations / honest limits**

- `voice_status` in the DB and the `.status` sidecar file can transiently disagree (sidecar is written before the DB update; both inside the same worker). The status endpoint prefers the DB but lets a `failed` sidecar override (adds `error`), so failures are never hidden.
- `consent_verified` in the voice-consent read is the persona-level creation consent flag; it is informational and not part of `voice_reply_allowed`.
- `/pause`-style caveat unchanged: there is still no worker queue, so voice synthesis runs in a FastAPI BackgroundTask.
- No new dependencies were added, so pinning is unchanged.
- Test count went 65 → 84 (19 new). Report sections 19–23 numbers left as-is (historical); roll-up updated.

---

## 25. Deployment Status (2026-11-19)

Scope: deployment readiness for the fixed target stack (Azure VM + Blob, Ollama+MOSS-TTS on a GPU host, SQLite unchanged). No ML behavior changes, no frontend changes, no SQLite schema changes, no queries against the real `mendaly.db`. Worked on branch `deployment/azure-readiness`.

**What was built**

| Component | Location | Status |
|---|---|---|
| Azure Blob storage backend behind `StorageBackend` (save/exists/read/iter_read/write_text/read_text/delete/ping); local disk stays the default | `backend/app/services/storage.py` | IMPLEMENTED AND VERIFIED (mocked-SDK unit tests) |
| Uploads route through storage service (`raw_s3_uri` = absolute path for local, blob key for azure; ffprobe duration on a temp file for blob uploads) | `backend/app/routers/uploads.py`, `services/ingest.py` | IMPLEMENTED AND VERIFIED (route tests + ingest-from-blob test) |
| Authenticated audio downloads now stream via `StreamingResponse` (`iter_read`) — no public blob URLs | `backend/app/routers/chat.py` | IMPLEMENTED AND VERIFIED (existing tests unchanged, all pass) |
| Blob deletion when owning upload/message/persona is deleted (account deletion + persona deletion); local file deletion as before | `backend/app/routers/users.py`, `personas.py`, `services/storage.py:delete_uri` | IMPLEMENTED AND VERIFIED (tests) |
| Production startup guards (`ENV=production`): refuse on `DEV_AUTH_BYPASS` truthy, missing `JWT_SECRET` (pre-existing), `TTS_BACKEND=remote` without `TTS_SERVICE_TOKEN`, wildcard/absent `CORS_ORIGINS` | `backend/app/config.py` | IMPLEMENTED AND VERIFIED (5 guard tests) |
| CORS origins from env (`CORS_ORIGINS`, comma-separated; `*` dev default, explicit list required in prod) | `backend/app/config.py`, `main.py` | IMPLEMENTED AND VERIFIED |
| `/health` expanded: database, Ollama, TTS (remote/stub/disabled), ffmpeg, storage backend + storage probe, Chroma path, Mem0 state; `degraded` (HTTP 200) when the GPU host is down | `backend/app/main.py` | IMPLEMENTED AND VERIFIED (4 new tests) |
| Timeouts + timing logs on every GPU-host call (Ollama `/api/chat`, TTS `/synthesize`) | `backend/app/services/llm.py`, `tts.py` | IMPLEMENTED AND VERIFIED (code path; logs only) |
| `backend/Dockerfile` (python:3.14-slim + ffmpeg, non-root, healthcheck), backend compose with `mendaly-data` volume for SQLite/Chroma/Mem0/HF cache | `backend/Dockerfile`, `docker-compose.yml`, `backend/.dockerignore` | WRITTEN, **NEVER BUILT/RUN** (no Docker on this machine) |
| GPU host compose: `ollama/ollama` + `ollama-pull` (pulls `qwen3:4b` + `nomic-embed-text`) with NVIDIA device reservation + healthcheck; `tts_server` container from `tts_server/Dockerfile` (pytorch CUDA base) | `docker-compose.gpu.yml`, `tts_server/Dockerfile`, `tts_server/.dockerignore` | WRITTEN, **NEVER BUILT/RUN** |
| `MIGRATION_PLAN.md` — SQLite→Azure PostgreSQL, Chroma→pgvector via Mem0 (`nomic-embed-text` kept, 768 dims; `backfill_memories.py` reindex), Alembic introduction, cutover/rollback | repo root | design only (per scope) |
| `DEPLOY.md` — Azure-for-Students path, budget alert, VM+NSG (80/443 public only), Caddy HTTPS, Blob container, GPU host setup (driver/CUDA, toolkit, compose, model pulls, `tts_eval.py` before wiring), full env tables for both machines, backup/restore, $0 GPU quota note + hourly-GPU fallback | repo root | written; **every step unverified** |
| Health of the deployment itself | — | NOT DEPLOYED anywhere; no Azure account or GPU in this environment |

**Additions to existing contracts (nothing removed or narrowed):** `/health` gained `checks` (object) and its `status` can now be `degraded` as well as `ok`. No request/response shapes of any other endpoint changed. `STORAGE_BACKEND=azure` is opt-in; `local` remains the default and is byte-compatible with previous behavior.

**New env vars:** `AZURE_STORAGE_CONNECTION_STRING`, `AZURE_STORAGE_CONTAINER` (`mendaly`), `CORS_ORIGINS`, `HEALTH_TIMEOUT`. New pinned dependency: `azure-storage-blob==12.31.1`. No other dependency changes.

**Docs checked instead of guessed (2026-11-19):** azure-storage-blob CHANGELOG/README on GitHub (current stable 12.31.1; 12.32.0b1 in beta), PyPI (12.31.1), Microsoft Learn Blob quickstart (`upload_blob`/`download_blob`), docs.ollama.com/docker (image `ollama/ollama`, `--gpus=all`, NVIDIA Container Toolkit apt repo, `OLLAMA_HOST`, healthcheck via `ollama list`), Docker Hub (`pytorch/pytorch:2.9.1-cuda12.8-cudnn9-runtime` exists; CUDA 12.8 suits A10-class GPUs), mem0 pgvector docs (provider `pgvector`, `connection_string`, `embedding_model_dims`, `hnsw`).

**Unverified / honest limits**

- Docker images were never built; compose files are YAML-validated only.
- No Azure resource was created; NSG/Caddy/Blob/`az` steps are written from docs, not executed.
- GPU host never run: Ollama pulls, tts_server container, MOSS synthesis quality, `scripts/tts_eval.py`.
- The azure storage path (uploads + audio streaming) is tested with a mocked SDK only — no real Blob round-trip.
- 413 duration-check path writes-then-deletes one blob in azure mode — functional but wasteful; noted, not changed.
- `/health` makes live upstream calls (Ollama, TTS, Blob container exists) bounded by `HEALTH_TIMEOUT` — intentional, cheap, and returns `degraded` rather than crashing.
- Seed credentials (`test@mendaly.dev`/`test123`) still seed on empty DBs — DEPLOY.md §5 covers deleting the seed user before going live.
- Azure for Students GPU quota is typically zero; see DEPLOY.md §8 — the GPU host likely needs an hourly GPU provider.
- Test count went 84 → 101 (17 new in `test_deployment.py`).
