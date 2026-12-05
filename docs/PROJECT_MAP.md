# Mendaly Project Map

## 1. Summary and architecture diagram

This file is a beginner-friendly map of the repository at `D:\mendaly`. It was built from read-only inspection of the files reported by `git ls-files` and `git status --short`. It does not contain secret values, personal data, or binary file contents.

Scope used for this map:

- Tracked files reported by `git ls-files`: **104**.
- Untracked files reported by `git status --short --untracked-files=all`: **2**.
- Total inventory entries documented below: **106**.
- Tracked binary media files (`frontend/assets/image.png`, `frontend/assets/logo.jpeg`) are listed as assets. Their bytes were not opened or described, as requested.
- Generated folders, virtual environments, caches, `.git`, and large binaries were excluded from detailed reading.
- No files were changed while building this map except the creation of this document.

Mendaly is an app for creating AI versions of important people from the user's own memories. The Expo mobile app talks to a FastAPI backend. The backend stores structured data in SQLite by default, stores memories in Mem0 with Chroma, calls Ollama for text generation and embeddings, uses ffmpeg plus faster-whisper for speech-to-text, and can send synthesis work to a separate GPU TTS service. Azure Blob storage is implemented as an option. Azure deployment files exist, but the repository's own docs say deployment was not executed locally and there was no Azure subscription, GPU, or verified network path in the audit environment.

```text
                         ┌──────────────────────────────┐
                         │ Expo / React Native frontend │
                         │ frontend/App.jsx             │
                         │ screens + components         │
                         └──────────────┬───────────────┘
                                        │ HTTP JSON + JWT
                                        │ EXPO_PUBLIC_API_URL
                                        ▼
┌───────────────────────────────────────────────────────────────────────────┐
│ FastAPI backend (backend/app/main.py)                                     │
│ routers -> services -> SQLAlchemy models -> SQLite/Postgres-ready URL     │
│                                                                           │
│ auth.py   users.py   personas.py   uploads.py   memories.py   chat.py     │
│                                                                           │
│ services: llm.py, memory.py, ingest.py, stt.py, tts.py, storage.py        │
└───────┬──────────────────┬──────────────────┬──────────────────┬──────────┘
        │                  │                  │                  │
        ▼                  ▼                  ▼                  ▼
  SQLAlchemy DB       Mem0 + Chroma       Ollama HTTP       Local disk / Azure Blob
  users, personas     persona-scoped      qwen3:4b           uploads, audio, status
  memories, chat      memory/RAG          nomic-embed-text
        │
        ▼
  ffmpeg + faster-whisper
  audio -> 16 kHz WAV -> transcript

                                        │ optional TTS_BACKEND=remote
                                        ▼
                         ┌──────────────────────────────┐
                         │ tts_server/ FastAPI service  │
                         │ /health, /synthesize         │
                         │ transformers | omni_proxy    │
                         │ or mock tone                 │
                         └──────────────┬───────────────┘
                                        ▼
                         MOSS-TTS model or vLLM-Omni endpoint

Production shape described in DEPLOY.md:
Internet -> Caddy TLS on backend VM -> backend on 127.0.0.1:8000
Separate GPU VM -> Ollama :11434 and TTS :8100, restricted by NSG
Backend state volume -> mendaly-data; TTS model cache -> tts-models
```

Important honesty notes:

- `DEPLOY.md:17` says nothing was executed in Azure, there was no subscription or GPU, and the first deploy should be treated as a rehearsal. It also says not to load real personal data until its verification checklist passes.
- `MIGRATION_PLAN.md:1` says PostgreSQL plus pgvector migration is design only and not executed.
- `MENDALY_BACKEND_STATUS_REPORT.md:541` says not to ship or load personal data until the listed blockers are resolved. Its newest sections are §§19-25; earlier sections are historical.

## 2. Folder overview

| Folder / area | Files in documented inventory | What lives here |
|---|---:|---|
| Repository root | 5 | Ignore rules, short README, deploy guide, migration plan, long audit report |
| `backend/` top level | 5 | Dockerfile, dependency pins, env example, ignore files |
| `backend/app/` core | 11 | FastAPI startup, config, DB, auth/security, models, schemas, serializers, persona reply engine |
| `backend/app/routers/` | 7 | HTTP endpoint groups |
| `backend/app/services/` | 7 | LLM, memory, ingest, STT, TTS, storage abstractions |
| `backend/scripts/` | 2 | Manual DB migration and memory backfill scripts |
| `backend/tests/` | 12 | Backend pytest suites |
| Docker root | 2 | CPU backend compose and GPU services compose |
| `frontend/` top level and assets | 10 | Expo config, package files, entry point, license, two binary images |
| `frontend/src/` core | 7 | API client, app/theme contexts, theme files, formatting helpers |
| `frontend/src/components/` | 10 | Active UI system plus legacy component files |
| `frontend/src/screens/` | 13 | All app screens plus stale barrel index |
| `ml/` | 1 tracked + 1 untracked | Empty tracked placeholder; untracked empty notebook |
| `tts_server/` | 11 | Separate GPU TTS service, env/config, engine, tests, eval tool |

Counts add up to 104 tracked files plus 2 untracked files.

## 3. File-by-file map

### 3.1 Repository root

| File | What it does | Important refs and notes |
|---|---|---|
| `.gitignore` | Keeps secrets, local databases, uploads, generated storage, caches, and virtual environments out of git. | Secret rules at `:18-22`; app data at `:12-17`; ignored root boilerplate at `:39-40`; `.venv312/` at `:42`. |
| `README.md` | Three-line placeholder README. | `:1-3`; the status report calls it a placeholder at `MENDALY_BACKEND_STATUS_REPORT.md:70`. |
| `DEPLOY.md` | Main Azure production runbook. Covers budget alerts, VM setup, Caddy HTTPS, Blob Storage, backend and GPU deployment, env tables, backup, teardown, and verification. | Honesty box at `:17`; seed account warning at `:95`; no migration runner at `:96`; env tables at `:184-235`; unverified list at `:280-286`. |
| `MIGRATION_PLAN.md` | Design-only plan to move SQLite and Chroma to Azure PostgreSQL plus pgvector with Alembic. | Design-only warning at `:1-3`; keep `nomic-embed-text` at 768 dimensions at `:5` and `:68`; rehearsal checklist at `:98-105`. |
| `MENDALY_BACKEND_STATUS_REPORT.md` | Long dated audit log of implementation status, risks, and work completed. Later sections supersede earlier ones. | Current roll-up at `:524-541`; frontend contract gaps at `:694-750`; deployment status at `:759-797`. |

### 3.2 `backend/` top level

| File | What it does | Important refs and notes |
|---|---|---|
| `backend/.dockerignore` | Controls the backend Docker build context. Keeps `.env.example`, excludes real `.env`, DB data, storage, tests, and caches. | `!.env.example` at `:3`; tests excluded at `:9`; Dockerfile excluded at `:15`. |
| `backend/.env.example` | Template for backend environment variables. It documents local defaults and production requirements without providing real secrets. | Full inventory is in section 6; TTS notes at `:42-46`; CORS requirement at `:48-49`; storage settings at `:54-59`. |
| `backend/.gitignore` | Ignores Python caches, real env files, the default SQLite DB, upload data, and the old JSON mirror file. | Env files at `:3`; DB at `:4`; uploads at `:5`; `storage/data.json` at `:8`. |
| `backend/Dockerfile` | Builds a Python backend image with ffmpeg, installs pinned requirements, creates a non-root user, and starts Uvicorn. | Base at `:3`; baked `ENV=development` at `:8`; ffmpeg at `:16`; requirements at `:23`; non-root setup at `:28-31`; healthcheck at `:35`; Uvicorn at `:38`. |
| `backend/requirements.txt` | Exact runtime dependency pins for FastAPI, SQLAlchemy, Mem0, Chroma, Ollama client libraries, faster-whisper, Azure Blob, JWT, HTTP, and pytest. | Installed by `Dockerfile:23`; `pytest` at `:13` is also installed into the runtime image. |

### 3.3 `backend/app/` core

| File | What it does | Important refs and notes |
|---|---|---|
| `backend/app/__init__.py` | Empty package marker. | No content. |
| `backend/app/config.py` | Loads all backend settings from environment variables and defines production startup guards. Importing it creates the upload directory. | Paths at `:8-15`; JWT at `:17-31`; CORS at `:34-39`; Ollama/Mem0 at `:43-50`; STT at `:52-58`; upload/ingest/chat limits at `:60-74`; TTS/storage at `:76-86`; production guards at `:88-103`. |
| `backend/app/database.py` | Builds SQLAlchemy engine and sessions, enables SQLite foreign keys, and creates missing tables. | Engine at `:6-15`; `get_db()` at `:22-27`; `init_db()` at `:30-33`. No migration runner is built in. |
| `backend/app/deps.py` | Shared FastAPI dependencies: bearer-token auth, persona ownership, and voice-reply checks. | Auth at `:13-33`; ownership at `:36-44`; reference audio search at `:47-60`; voice gate at `:63-79`. |
| `backend/app/main.py` | Creates the FastAPI app, applies CORS, initializes DB and seed data, includes routers, and serves `/health`. | CORS at `:17-32`; startup at `:34-42`; health helpers at `:45-99`; `/health` at `:101-120`. Startup work happens on import. |
| `backend/app/models.py` | SQLAlchemy schema for users, consent, privacy, personas, synthesized profiles, uploads, memories, sessions, and messages. | User at `:18-28`; consent/privacy at `:31-45`; persona at `:48-67`; profile/consent logs at `:70-96`; uploads/memories at `:99-128`; sessions/messages at `:131-153`. |
| `backend/app/persona_engine.py` | Builds the persona system prompt, searches memories, calls the LLM, and returns an offline fallback if Ollama is unavailable. | Prompt at `:14-36`; fallback at `:39-48`; `generate_reply()` at `:51-80`; called by `routers/chat.py:175`. |
| `backend/app/schemas.py` | Pydantic request models for auth, consent, persona creation, memory approval, chat, voice toggles, and privacy. | Auth at `:6-14`; consent at `:17-21`; persona models at `:24-42`; memory approval at `:45-55`; chat/voice at `:58-64`; privacy at `:67-68`. |
| `backend/app/security.py` | Password hashing and JWT creation/decoding. Uses PBKDF2 and HS256. | Iterations at `:10`; hash/verify at `:13-25`; JWT create/decode at `:28-40`. |
| `backend/app/seed.py` | Creates a fixed demo user, persona, consent records, profile, memories, and one message when the DB is empty. | Empty-DB guard at `:23-27`; user/consent at `:29-39`; persona/profile at `:41-72`; memories/message at `:74-95`. Credentials are intentionally not reproduced here. |
| `backend/app/serializers.py` | Converts SQLAlchemy rows into API dictionaries and normalizes timestamps. | `iso()` at `:4-9`; user at `:12-19`; persona at `:22-33`; memory at `:36-45`; message at `:48-62`. Password hash is omitted from user output. |

### 3.4 `backend/app/routers/`

| File | What it does | Important refs and notes |
|---|---|---|
| `backend/app/routers/__init__.py` | Empty package marker. | No content. |
| `backend/app/routers/auth.py` | Public signup and login endpoints. Returns JWT plus basic user fields. | Prefix at `:10`; token payload at `:13-21`; signup at `:24-38`; login at `:41-47`. |
| `backend/app/routers/chat.py` | Message history, chat generation, voice metadata, polling status, and authenticated audio streaming. | Session helper at `:25-36`; voice worker at `:39-63`; history at `:66-75`; audio at `:78-103`; status at `:106-133`; chat at `:136-219`. |
| `backend/app/routers/memories.py` | Lists approved memories, approves candidate memories into Mem0, and deletes a memory row. | List at `:19-30`; approve at `:33-106`; delete at `:109-121`. |
| `backend/app/routers/personas.py` | Creates/lists/deletes personas and toggles persona voice state. | List at `:14-19`; create at `:22-62`; voice read/toggle at `:65-84`; delete at `:87-106`. |
| `backend/app/routers/uploads.py` | Accepts text/audio uploads, validates them, writes metadata, and starts background ingestion. Also exposes status, pause, and candidates. | Ownership at `:20-29`; upload at `:32-122`; status/pause/candidates at `:125-147`. |
| `backend/app/routers/users.py` | User profile, consent, privacy, account deletion, and a stub export endpoint. | Helper at `:19-22`; `/users/me` at `:25-27`; consent at `:30-42`; privacy at `:45-55`; delete at `:58-91`; export stub at `:94-97`. |
| `backend/app/routers/../` | Not a file; shown only to explain imports. | Router modules are mounted by `backend/app/main.py:37-42`. |

The final row above is not a tracked file and is not part of the 104 count; it is included only because the section table would otherwise hide how routers are mounted.

### 3.5 `backend/app/services/`

| File | What it does | Important refs and notes |
|---|---|---|
| `backend/app/services/__init__.py` | Package marker that exports only `llm` and `memory` in `__all__`. | `:1-3`. Other services are imported as explicit submodules. |
| `backend/app/services/ingest.py` | Background upload processor. Reads bytes, transcribes audio, extracts candidate memories with the LLM, and saves candidates as unapproved rows. | State notes at `:1-11`; extraction prompt/parser at `:28-82`; file reading at `:85-140`; job handling at `:143-205`. |
| `backend/app/services/llm.py` | Ollama HTTP client. Builds prompts with memory context and calls `/api/chat`. | Memory header at `:11-13`; error type at `:16-17`; message building at `:20-53`; request at `:56-79`; `generate()` at `:82-102`; unused `generate_stream()` at `:105-137`. |
| `backend/app/services/memory.py` | Persona-scoped Mem0 service with Chroma and Ollama, plus SQLite keyword fallback when Mem0 is unavailable. | Contract at `:1-11`; global state at `:21-22`; Mem0 init at `:35-83`; fallback at `:110-145`; add/search/list/delete at `:148-238`. Embedding size is hardcoded at `:66` as 768. |
| `backend/app/services/storage.py` | Storage abstraction with local disk and Azure Blob backends for audio/status objects. | Interface at `:23-55`; local backend at `:58-113`; Azure backend at `:116-198`; factory at `:201-214`; `delete_uri()` at `:217-228`. |
| `backend/app/services/stt.py` | Speech-to-text helper using ffmpeg conversion and faster-whisper. Also provides duration probing. | Tool checks at `:25-30`; lazy model at `:33-52`; conversion/duration at `:55-102`; transcription at `:105-121`. |
| `backend/app/services/tts.py` | Backend TTS client with `stub`, `remote`, and `disabled` modes. Does not load a model itself. | Stub WAV at `:25-36`; dispatch at `:39-48`; remote HTTP call at `:51-82`. |

### 3.6 `backend/scripts/`

| File | What it does | Important refs and notes |
|---|---|---|
| `backend/scripts/backfill_memories.py` | Manual one-off script that loads approved SQLite memories into Mem0, scoped by persona. | Manual warning at `:1-10`; Mem0 setup at `:26` and `:50`; query at `:54-56`; add at `:69`. Reruns can create duplicates. |
| `backend/scripts/migrate_001_voice_columns.py` | Manual SQLite migration adding three voice metadata columns to `mendly_messages`. | Purpose at `:1-6`; CLI at `:9`; SQLite-only guard at `:28`; column checks/ALTERs at `:38-46`; commit at `:54`. Not wired into container startup. |

### 3.7 `backend/tests/`

| File | What it does | Important refs and notes |
|---|---|---|
| `backend/tests/conftest.py` | Shared pytest setup. Redirects config to a temp directory and provides client, DB, user, persona, and auth-header fixtures. | Env overrides at `:6-14`; sys.path at `:16`; fixtures at `:22`, `:29`, `:40`, `:58`, `:70`, `:78`. Uses real FastAPI and SQLite; external services are not globally mocked. |
| `backend/tests/test_chat_wiring.py` | Tests chat happy path and offline reply fallback. | Happy path at `:8`; LLM/memory mocks at `:14-22`; fallback at `:27-41`. |
| `backend/tests/test_deployment.py` | Tests Azure Blob adapter with a fake SDK, production guards, and `/health` states. | Fake SDK at `:17-78`; Azure tests at `:90-198`; guards at `:253-273`; health at `:287-323`. Uses fake test values only. |
| `backend/tests/test_frontend_contract.py` | Tests API fields and status codes that the frontend depends on. | `/users/me` at `:73`; voice consent at `:91`; voice chat at `:128`; length limit at `:189`; audio status/download at `:227-305`. |
| `backend/tests/test_ingest.py` | Tests upload validation and ingestion to approved memory. | Text path at `:27`; failures at `:49` and `:62`; audio at `:79`; limits at `:114-151`; end-to-end at `:163`; approval at `:192`. Mocks LLM/STT/Mem0. |
| `backend/tests/test_llm.py` | Unit-tests prompt building, Ollama response parsing, errors, logging, and streaming. | Tests at `:8-89`. Mocks HTTP and `_ollama_json`; no real Ollama. |
| `backend/tests/test_memory.py` | Unit-tests Mem0 wrapper scoping, fallback search, list, add, and delete. | Tests at `:12-137`. Uses MagicMock plus real temp SQLite. |
| `backend/tests/test_ollama_integration.py` | Optional real Ollama and Mem0 smoke test. Skipped by default. | Skip gate at `:16-17`; real LLM at `:22-25`; Mem0 add/search at `:34-40`. Enable with `MENDALY_RUN_OLLAMA_TESTS=1`. |
| `backend/tests/test_security.py` | Tests auth, protected routes, cross-user access, duplicate signup, bad credentials, invalid tokens, and no hash leakage. | Protected list at `:11`; 401 test at `:31`; signup/login at `:38`; ownership tests at `:85-131`; hash leak check at `:141`. Real TestClient and temp SQLite. |
| `backend/tests/test_stt.py` | Unit-tests STT text joining, language override, and ffmpeg errors. | Tests at `:6-54`. Mocks model and subprocess; no real audio model. |
| `backend/tests/test_stt_integration.py` | Optional real faster-whisper smoke test with a generated sine-wave WAV. Skipped by default. | Skip gate at `:17-18`; WAV generator at `:23`; test at `:35-43`. Enable with `MENDALY_RUN_STT_TESTS=1`. |
| `backend/tests/test_tts.py` | Tests voice consent, ownership, reference audio, stub playback, failure paths, and remote client behavior. | Consent at `:61` and `:74`; happy path at `:101`; failure/disabled at `:119` and `:140`; remote at `:152-169`. No real GPU service. |

### 3.8 Docker files at repository root

| File | What it does | Important refs and notes |
|---|---|---|
| `docker-compose.yml` | CPU backend VM compose file. Builds backend, binds port 8000 to localhost, and pins state to `mendaly-data`. | Build at `:9-14`; port at `:14`; env file at `:15-16`; volume paths at `:19-26`; healthcheck at `:28-33`. |
| `docker-compose.gpu.yml` | GPU host compose file. Runs Ollama, a one-shot model puller, and the TTS service. | Ollama at `:11-35`; model pull at `:37-47`; TTS at `:49-74`; volumes at `:76-78`. Requires NVIDIA driver/toolkit. |

### 3.9 `frontend/` top level and assets

| File | What it does | Important refs and notes |
|---|---|---|
| `frontend/.gitignore` | Ignores Node modules, Expo and native build outputs, debug files, local env files, and generated native folders. | Dependencies at `:3-10`; native folders at `:12-19` and `:39-41`; env files at `:33-34` and `:43-44`. |
| `frontend/App.jsx` | App root. Sets up providers, navigation, custom tab bar, route gating, and intro splash overlay. | Imports at `:8-29`; intro splash at `:35-82`; tab bar at `:85-145`; main tabs at `:147-159`; routes at `:161-214`; providers at `:252-260`. |
| `frontend/LICENSE` | Expo-template MIT license text. | `:1-21`; copyright is attributed to Expo at `:3`. |
| `frontend/app.json` | Expo static config for app name, icon, orientation, UI style, platform settings, and plugins. | Identity/style at `:3-9`; platform config at `:10-18`; plugins at `:19-22`. |
| `frontend/assets/image.png` | Tracked PNG image asset. | Binary media. Documented as an asset only; contents not opened. |
| `frontend/assets/logo.jpeg` | Tracked JPEG logo used by Expo config and UI components. | Binary media. Referenced by `frontend/app.json:7` and `:15`; contents not opened. |
| `frontend/index.js` | Expo entry point that registers `App` as the root component. | `:1-4`. |
| `frontend/jsconfig.json` | JS editor/tooling config with `@/*` alias and `checkJs`. | Compiler options at `:2-12`; includes at `:14-19`; excludes at `:20-22`. |
| `frontend/package-lock.json` | Generated npm lockfile for reproducible installs. | Lockfile v3 at `:4`; root package block at `:7`. Do not hand-edit. |
| `frontend/package.json` | Expo app manifest with dependencies and start scripts. | Identity at `:2-4`; dependencies at `:5-20`; scripts at `:21-26`; private flag at `:27`. No lint/test script is defined. |

### 3.10 `frontend/src/` core

| File | What it does | Important refs and notes |
|---|---|---|
| `frontend/src/api/index.js` | Single HTTP client for the backend. Stores JWT/user in SecureStore, adds bearer token, handles 401, and wraps all API calls. | Base URL at `:7`; session keys/store at `:9-41`; request wrapper at `:59-71`; endpoint map at `:73-177`; upload at `:107-135`; audio helpers at `:152-170`. |
| `frontend/src/context/AppContext.js` | Global app state for user, consent flag, personas, memories, chats, draft, and all domain actions. | State at `:21-28`; boot restore at `:52-70`; auth at `:72-96`; consent/delete at `:98-106`; persona actions at `:111-133`; memory actions at `:135-144`; chat at `:146-163`; provider value at `:165-176`. |
| `frontend/src/context/ThemeContext.js` | Theme provider for system/light/dark preference. Persists choice in AsyncStorage and exposes `useTheme()`. | Storage key/values at `:6-7`; load/save at `:16-29`; mode resolution at `:31-39`; hook at `:44-47`. |
| `frontend/src/theme/index.js` | Theme registry with palettes, spacing, radii, `getTheme()`, and legacy `C` colors. | Exports at `:1-9`; `getTheme()` at `:11-18`; legacy `C` at `:20-28`. |
| `frontend/src/theme/palette.js` | Dark and light color objects. | Dark palette at `:1-17`; light palette at `:19-35`. |
| `frontend/src/theme/responsive.js` | Hook that scales sizes and fonts from a 390x844 design base and caps tablet width. | Base at `:4-5`; hook at `:7-27`; tablet width at `:24-25`. |
| `frontend/src/utils.js` | Formatting helpers, media source labels, and upload consent constant. | Greeting/time/date at `:1-16`; initial at `:18`; source labels at `:21-27`; `UPLOAD_CONSENT` at `:29-33`. |
| `frontend/src/constants/voiceConsent.js` | Placeholder copy for the voice-cloning consent screen. | Warning at `:1-2`; object fields at `:3-17`; consent-settings hint at `:15`. |

### 3.11 `frontend/src/components/`

| File | What it does | Important refs and notes |
|---|---|---|
| `frontend/src/components/AppLogo.jsx` | Renders the Mendly logo asset with rounded container and theme-aware background. | Asset requires at `:5-6`; render at `:25-29`. Used by `App.jsx:11` and splash screens. |
| `frontend/src/components/Icon.jsx` | SVG icon set with named paths such as home, chat, mic, send, and lock. | Icons at `:4-151`; renderer at `:153-166`. No active import was found. |
| `frontend/src/components/Input.jsx` | Legacy text input wrapper. | Invalid theme import at `:3`; placeholder/styles at `:8-26`. No active import was found. |
| `frontend/src/components/MendlyMark.jsx` | Legacy decorative mark made from dots and a curve. | Invalid `P` import at `:3`; usage at `:10-19`. No active import was found. |
| `frontend/src/components/Screen.jsx` | Legacy safe-area screen wrapper. | Hooks at `:4-10`; render at `:21-34`. Active screens use `ui.js` `Screen` instead. |
| `frontend/src/components/ScreenHeader.jsx` | Legacy branded header with back button. | Brand bar at `:7-18`; header at `:20-41`. Active screens use `ui.js` `Header` instead. |
| `frontend/src/components/ThemeSettings.jsx` | Active radio UI for system/light/dark theme preference. | Options at `:5-9`; hook at `:12`; handler at `:21-35`; selection UI at `:44-46`. Used by `SettingsScreen.jsx:21`. |
| `frontend/src/components/UserAvatar.jsx` | Legacy circular initial avatar. | Invalid `P` import at `:3`; avatar at `:5-19`. Active avatar is in `ui.js:174`. |
| `frontend/src/components/index.js` | Stale barrel file re-exporting common components. | Exports at `:1-6`; points to missing `./Button` and `./Card`, and to legacy components. |
| `frontend/src/components/ui.js` | Main active design system: screen, header, typography, buttons, chips, fields, rows, cards, levels, stats, avatars, and empty states. | Theme helper at `:7-11`; primitives at `:13-191`; styles at `:193-276`. Imported by active screens. |

### 3.12 `frontend/src/screens/`

| File | What it does | Important refs and notes |
|---|---|---|
| `frontend/src/screens/AddMemoryScreens.jsx` | Three screens for choosing a memory source, recording/uploading it, polling processing, and reviewing candidates. | Source types at `:18-26`; consent/persona selection at `:28-94`; recorder at `:99-164`; processing at `:166-285`; review at `:287-357`. |
| `frontend/src/screens/AuthScreens.jsx` | Onboarding, signup, and login screens plus an unused duplicate splash screen. | Duplicate splash at `:7-28`; onboarding at `:30-66`; signup at `:68-115`; login at `:117-173`. Placeholder auth buttons at `:108-112` and `:152-164`. |
| `frontend/src/screens/ConsentSettingsScreen.jsx` | First-run consent screen with four opt-in toggles and save action. | Defaults at `:8-14`; save/reset at `:16-23`; rows at `:32-55`. |
| `frontend/src/screens/HomeScreen.jsx` | Dashboard with greeting, counts, latest persona, and shortcuts. | Navigation helper at `:30-33`; stats at `:37-44`; latest persona at `:46-59`; shortcuts at `:61-70`. |
| `frontend/src/screens/MemoriesScreens.jsx` | Memory library with search/filter chips and a detail screen with revoke/delete. | Filters at `:7-20`; list at `:22-61`; detail/revoke at `:64-120`. |
| `frontend/src/screens/PersonaChatScreen.jsx` | Chat UI for a persona, including voice toggle, polling, and audio playback. | Play button at `:13-22`; voice bubble/player at `:24-70`; main screen at `:72-194`; send/toggle at `:95-122`; message rendering at `:150-170`. |
| `frontend/src/screens/PersonaMakerScreens.jsx` | Four-step persona creation wizard: identity, personality, boundaries, and final consent. | Identity at `:15-44`; personality at `:46-69`; boundaries at `:71-109`; ready/create at `:111-159`. |
| `frontend/src/screens/PersonasScreen.jsx` | Lists personas and starts the persona builder. | Create action at `:10-13`; list at `:18-37`; create button at `:38`. |
| `frontend/src/screens/ProfileScreens.jsx` | Profile summary plus privacy/data controls for auto-delete and export. | Profile/navigation at `:7-29`; privacy screen at `:33-65`; auto-delete save at `:37-40`; export at `:42-45`. |
| `frontend/src/screens/SettingsScreen.jsx` | Settings screen with active theme controls and placeholder rows/account actions. | Placeholder rows at `:6-11`; theme at `:21`; inactive rows at `:24-35`; logout/delete buttons at `:38-45`. |
| `frontend/src/screens/SplashScreen.jsx` | Logged-out landing screen with logo, tagline, get-started, and login buttons. | Hook imports at `:4-6`; logo/title at `:22-30`; buttons at `:32-44`. Registered by `App.jsx:185`. |
| `frontend/src/screens/VoiceConsentScreen.jsx` | Consent screen for enabling AI voice on one persona and linking to global consent settings. | Route/persona at `:7-11`; missing `useTheme` usage at `:10`; enable action at `:25-37`; copy/UI at `:39-79`. |
| `frontend/src/screens/index.js` | Stale screen barrel with broken exports. | Exports at `:1-7` point to missing files and use default exports where screens use named exports. |

### 3.13 `ml/`

| File | What it does | Important refs and notes |
|---|---|---|
| `ml/.gitkeep` | Empty tracked placeholder that keeps `ml/` in git. | No content. Model work lives in external Ollama/Hugging Face services, not this folder. |

### 3.14 `tts_server/`

| File | What it does | Important refs and notes |
|---|---|---|
| `tts_server/.dockerignore` | Keeps env files, caches, eval output, and tests out of the TTS Docker build context. | Env exclusion at `:1-2`; eval/tests at `:6-7`. |
| `tts_server/.gitignore` | Ignores Python caches, virtualenvs, eval output, and temporary WAV files. | Caches/venvs at `:1-3`; eval output at `:5`; temp WAVs at `:6`. |
| `tts_server/Dockerfile` | GPU image for the TTS FastAPI wrapper. | Base CUDA image at `:14`; baked `ENV=production` at `:19`; HF cache at `:20`; requirements at `:24`; `transformers==5.23.0` at `:26`; port at `:31`; healthcheck at `:33-34`; start at `:36`. |
| `tts_server/README.md` | Operator guide for model choice, engines, GPU deploy, by-ear evaluation, security, and tests. | Verification status at `:39-54`; deploy at `:59-81`; eval at `:103-111`; tests at `:122-126`. |
| `tts_server/app/config.py` | Env parsing, production token guard, engine/model defaults, and request limits for the TTS server. | Env/token guard at `:9-23`; engine default at `:29`; transformer defaults at `:32-34`; Omni settings at `:37-40`; limits at `:42-43`. |
| `tts_server/app/engine.py` | Single swap point for TTS backends with `synthesize(...) -> wav bytes`. | Mock tone at `:37-48`; dispatcher at `:51-63`; transformers path at `:66-101`; Omni proxy at `:139-167`. |
| `tts_server/app/main.py` | FastAPI HTTP wrapper. `/health` is open; `/synthesize` is bearer protected. | Token check at `:36-41`; health at `:44-46`; synthesize at `:49-86`. |
| `tts_server/requirements.txt` | Minimal pinned dependencies for the HTTP wrapper. | FastAPI/uvicorn/multipart/httpx at `:1-4`. It does not include pytest or all model dependencies. |
| `tts_server/scripts/tts_eval.py` | Manual by-ear evaluation harness that renders English, Hindi, and Hinglish sentences using a reference voice. | Purpose at `:1-10`; flags at `:32-37`; engine creation at `:39`; output at `:54-55`. |
| `tts_server/tests/conftest.py` | Test bootstrap forcing mock engine, test token, and development env. | `:1-9`; uses `os.environ.setdefault`, so exported production vars can override it. |
| `tts_server/tests/test_server.py` | Six API-level tests for health, auth, validation, and error paths using the mock engine. | Tests at `:9-80`; no real GPU model path is covered. |

### 3.15 Untracked files

| File | What it does | Important refs and notes |
|---|---|---|
| `backend/mendaly.db.bak` | Untracked SQLite backup, 122,880 bytes. Structure only was inspected; no row values were printed. | Tables: `users`, consent/privacy settings, personas, consent logs, synthesized profiles, uploads, memories, sessions, messages. Columns match the voice-enabled schema, including `is_voice_enabled`, `voice_audio_key`, and message voice fields in current app code. |
| `ml/voice.ipynb` | Untracked, empty Jupyter notebook with one blank code cell and Python 3 metadata. | `ml/voice.ipynb:2-37`; no model code or outputs. Commit `5ee8dee` says `Untrack voice notebook`. |

## 4. Request walkthroughs

### a. Sign up and log in

1. User opens the app. Unauthenticated routes are Splash, Onboarding, SignUp, and Login at `frontend/App.jsx:182-189`.
2. Signup form calls `signUp` at `frontend/src/screens/AuthScreens.jsx:84`; login form calls `logIn` at `frontend/src/screens/AuthScreens.jsx:132`.
3. `frontend/src/context/AppContext.js:72-81` calls `api.signUp`, saves token/user with SecureStore, loads personas and memories, and sets `consentDone` to false. Login does the same at `:83-92` but sets `consentDone` to true.
4. `frontend/src/api/index.js:74-78` posts to `/auth/signup` or `/auth/login`; `frontend/src/api/index.js:17-41` handles secure session storage.
5. Backend signup is `backend/app/routers/auth.py:24-38`; login is `:41-47`. Password hashing and JWT generation are in `backend/app/security.py:13-40`.
6. A 401 from any API call invokes the unauthorized handler at `frontend/src/api/index.js:62-65`; `frontend/src/context/AppContext.js:46-50` resets local session state.

### b. Consent and persona creation

1. New users land on `ConsentSettings` because `frontend/App.jsx:196` chooses it when `consentDone` is false.
2. `frontend/src/screens/ConsentSettingsScreen.jsx:8-23` holds local toggles and calls `saveConsent`.
3. `frontend/src/context/AppContext.js:98-101` calls `api.saveConsent`; `frontend/src/api/index.js:80-81` sends `PUT /users/:id/consent`.
4. Backend writes consent flags at `backend/app/routers/users.py:30-42` into the model defined at `backend/app/models.py:31-38`.
5. Persona creation starts from Home or Personas at `frontend/src/screens/HomeScreen.jsx:30-33` and `frontend/src/screens/PersonasScreen.jsx:10-13`.
6. The wizard edits `draft` at `frontend/src/screens/PersonaMakerScreens.jsx:15-109`; final consent and creation are at `:111-159`.
7. `frontend/src/context/AppContext.js:111-116` calls `api.createPersona`; `frontend/src/api/index.js:89-90` posts `{ draft, consent }`.
8. `backend/app/routers/personas.py:22-62` creates the `Persona`, consent log, and synthesized profile rows.

### c. Memory upload, transcription, extraction, and approval

1. User selects a persona and ticks local consent in `frontend/src/screens/AddMemoryScreens.jsx:28-94`.
2. Recording/picking happens at `frontend/src/screens/AddMemoryScreens.jsx:99-164`; multipart upload is at `frontend/src/api/index.js:107-135`.
3. Backend upload endpoint is `backend/app/routers/uploads.py:32-122`. It validates extension/size, stores bytes, optionally probes duration, creates a `RawMemoryUpload` row, and starts `ingest.run_upload_job()` at `:116`.
4. Ingest reads bytes/text at `backend/app/services/ingest.py:85-140`. Audio is converted and transcribed through `backend/app/services/stt.py:55-121`.
5. Candidate extraction uses the LLM prompt/parser at `backend/app/services/ingest.py:28-82` and stores unapproved rows.
6. Frontend polls status at `frontend/src/screens/AddMemoryScreens.jsx:206-221` using `GET /uploads/:id/status` from `frontend/src/api/index.js:137-138`.
7. Candidates are loaded at `frontend/src/screens/AddMemoryScreens.jsx:296-304` using `frontend/src/api/index.js:143-144`.
8. Approval at `frontend/src/screens/AddMemoryScreens.jsx:309-315` calls `POST /personas/:id/memories/approve`; backend handles it at `backend/app/routers/memories.py:33-106` and pushes approved text into Mem0 at `:93-106`.

### d. Chat reply with memory/RAG

1. `frontend/src/screens/PersonaChatScreen.jsx:91-93` loads history with `api.listMessages`; API wrapper is `frontend/src/api/index.js:146-147`.
2. Sending text calls `sendChat` at `frontend/src/context/AppContext.js:151-163`, which optimistically adds the user's message and posts via `frontend/src/api/index.js:149-150`.
3. Backend chat endpoint is `backend/app/routers/chat.py:136-219`. It checks ownership and message length, gets or creates a session, loads the last 8 messages, and stores the user's message.
4. `backend/app/persona_engine.py:14-36` builds the prompt. `backend/app/services/memory.py:110-145` searches persona memories; `backend/app/services/llm.py:56-102` calls Ollama.
5. If Ollama raises `LLMUnavailableError`, `backend/app/persona_engine.py:39-48` returns an offline-labelled fallback reply.
6. Backend stores the AI message and queues a memory write at `backend/app/routers/chat.py:175-200`, then serializes output through `backend/app/serializers.py:48-62`.
7. Frontend appends the reply at `frontend/src/context/AppContext.js:155-162` and renders it at `frontend/src/screens/PersonaChatScreen.jsx:150-170`.

### e. Voice reply, polling, and playback

1. The chat voice toggle is enabled only when `persona.is_voice_enabled` at `frontend/src/screens/PersonaChatScreen.jsx:83-85`.
2. If voice is not enabled, the screen routes to `VoiceConsent` at `frontend/src/screens/PersonaChatScreen.jsx:109-118`.
3. `frontend/src/screens/VoiceConsentScreen.jsx:25-37` calls `setPersonaVoice(true)`; this reaches `POST /personas/:id/voice` via `frontend/src/context/AppContext.js:118-122` and `frontend/src/api/index.js:95-96`.
4. Backend toggles and reads persona voice state at `backend/app/routers/personas.py:65-84`; the chat voice gate is `backend/app/deps.py:63-79`.
5. When a voice chat is sent, backend queues `tts.speak()` at `backend/app/routers/chat.py:52-63` and `:204-218`. TTS dispatch is `backend/app/services/tts.py:39-48`.
6. The reply contains voice metadata. Frontend polls `api.pollMessageAudio` every 1.5 seconds for up to 120 seconds at `frontend/src/screens/PersonaChatScreen.jsx:24-70`; API wrapper is `frontend/src/api/index.js:152-167`.
7. Backend status endpoint is `backend/app/routers/chat.py:106-133`; audio download endpoint is `:78-103`.
8. Ready audio is played with `expo-audio` and a bearer token at `frontend/src/screens/PersonaChatScreen.jsx:13-22` and `:69`.

### f. Export, privacy, and deletion

1. Profile navigates to Privacy and Settings at `frontend/src/screens/ProfileScreens.jsx:23-25`.
2. Auto-delete preference is saved through `api.updatePrivacy` at `frontend/src/screens/ProfileScreens.jsx:37-40` and `frontend/src/api/index.js:175-176`; backend is `backend/app/routers/users.py:45-55`.
3. Export button calls `api.exportData` at `frontend/src/screens/ProfileScreens.jsx:42-45` and `frontend/src/api/index.js:172-173`. Backend export at `backend/app/routers/users.py:94-97` is currently a stub returning `true`; it exports nothing.
4. Account delete API call exists at `frontend/src/api/index.js:83-84`; context implementation is `frontend/src/context/AppContext.js:103-106`.
5. Backend account deletion is `backend/app/routers/users.py:58-91`. It removes persona DB rows, consent/privacy rows, the user row, and storage objects for uploads/audio.
6. Persona deletion is `backend/app/routers/personas.py:87-106`; memory revocation is `backend/app/routers/memories.py:109-121`.
7. Settings screen currently does not wire its logout/delete buttons to the context actions: `frontend/src/screens/SettingsScreen.jsx:38-45`.

## 5. ML model call table

| Purpose | Model / engine | Configured at | Called at | Local verification status |
|---|---|---|---|---|
| Persona chat generation | Ollama chat model, default `qwen3:4b` | `backend/.env.example:12`; `backend/app/config.py:44` | `backend/app/services/llm.py:56-102`; prompt from `backend/app/persona_engine.py:14-36` | Unit tests mock HTTP. Optional real test at `backend/tests/test_ollama_integration.py:22-25`, skipped by default. |
| Memory extraction from uploads | Ollama chat model via `llm.generate()` | Same Ollama settings as chat | `backend/app/services/ingest.py:28-82` | Unit tests mock `llm.generate` in `backend/tests/test_ingest.py`. |
| Mem0 memory LLM | `MEM0_LLM_MODEL`, default `qwen3:4b` | `backend/.env.example:16`; `backend/app/config.py:47` | `backend/app/services/memory.py:35-83` | Optional real Ollama test only; default tests use mocks/fallback. |
| Embeddings | `nomic-embed-text`, hardcoded 768 dimensions | `backend/.env.example:17`; `backend/app/config.py:48`; dimension at `backend/app/services/memory.py:66` | Mem0/Chroma setup at `backend/app/services/memory.py:44-83` | No GPU/vector service was verified locally. |
| Persona memory retrieval | Mem0 search with SQLite keyword fallback | `backend/app/services/memory.py:1-11` | `backend/app/persona_engine.py:51-80` calls `memory.search()` | Unit tests at `backend/tests/test_memory.py:37-84`. |
| Speech-to-text | faster-whisper, default `small`, CPU, `int8` | `backend/.env.example:22-25`; `backend/app/config.py:52-55` | `backend/app/services/stt.py:33-52` and `:105-121` | Unit tests mock model; optional real test skipped by default. |
| Audio normalization | ffmpeg/ffprobe to 16 kHz mono WAV | `backend/.env.example:26-27`; `backend/app/config.py:57-58` | `backend/app/services/stt.py:55-102` | Unit tests mock subprocess/shutil. |
| Backend TTS stub | Generated short WAV tone; no text/reference used | `backend/app/config.py:77` default `stub` | `backend/app/services/tts.py:25-36` | Tested in `backend/tests/test_tts.py`. |
| Backend TTS remote | HTTP call to separate TTS service | `backend/.env.example:43-46`; `backend/app/config.py:78-80` | `backend/app/services/tts.py:51-82` | Tests mock `httpx.post`; no real GPU service. |
| TTS server mock | Generated 440 Hz tone | `tts_server/app/config.py:29` with `TTS_ENGINE=mock` | `tts_server/app/engine.py:37-48` | Main TTS server test path. |
| TTS server transformers | MOSS-TTS via transformers, default `OpenMOSS-Team/MOSS-TTS-v1.5` | `tts_server/app/config.py:32-34` | `tts_server/app/engine.py:66-101` | Docs say never executed on GPU locally. |
| TTS server Omni proxy | vLLM-Omni/SGLang-Omni OpenAI-compatible `/v1/audio/speech` | `tts_server/app/config.py:37-40` | `tts_server/app/engine.py:139-167` | Docs describe it as unexecuted. |

## 6. Config and environment variables

No secret values are included. Where a value is operator-supplied, the table says so.

### 6.1 Frontend

| Variable | Example / default | Purpose | Ref |
|---|---|---|---|
| `EXPO_PUBLIC_API_URL` | `http://localhost:8000` | Backend base URL used by the mobile app. | `frontend/src/api/index.js:7` |

### 6.2 Backend

| Variable | Example / default | Purpose | Ref |
|---|---|---|---|
| `ENV` | `development` | Runtime mode. `production` enables startup guards. | `backend/app/config.py:10` |
| `DEV_AUTH_BYPASS` | Do not set | Legacy flag. Production refuses if truthy. | `backend/.env.example:2`; `backend/app/config.py:89-95` |
| `JWT_SECRET` | Operator-supplied secret; value omitted | Signs JWTs. Required in production. `MENDALY_JWT_SECRET` is a legacy alias. | `backend/app/config.py:17-28` |
| `JWT_EXPIRE_MINUTES` | `60` | Access-token lifetime. | `backend/app/config.py:31` |
| `DATABASE_URL` | `sqlite:///./mendaly.db` | SQLAlchemy database URL. | `backend/app/config.py:13` |
| `UPLOAD_DIR` | `./storage/uploads` | Uploaded file staging directory. | `backend/app/config.py:14-15` |
| `OLLAMA_BASE_URL` | `http://127.0.0.1:11434` | Ollama endpoint. | `backend/app/config.py:43` |
| `OLLAMA_MODEL` | `qwen3:4b` | Chat/generation model. | `backend/app/config.py:44` |
| `OLLAMA_TIMEOUT` | `90` | Ollama timeout in seconds. | `backend/app/config.py:45` |
| `MEM0_LLM_MODEL` | `qwen3:4b` | Mem0 LLM model. | `backend/app/config.py:47` |
| `MEM0_EMBEDDER_MODEL` | `nomic-embed-text` | Mem0 embedding model. | `backend/app/config.py:48` |
| `CHROMA_PATH` | `./storage/chroma` | Local vector DB directory. | `backend/app/config.py:49` |
| `MEM0_HISTORY_PATH` | `./storage/mem0_history.db` | Mem0 history DB path. | `backend/app/config.py:50` |
| `STT_MODEL` | `small` | faster-whisper model size. | `backend/app/config.py:52` |
| `STT_DEVICE` | `cpu` | STT device. | `backend/app/config.py:53` |
| `STT_COMPUTE_TYPE` | `int8` | STT quantization type. | `backend/app/config.py:54` |
| `STT_LANGUAGE` | Empty means auto-detect | Optional language code such as `hi` or `en`. | `backend/app/config.py:55` |
| `FFMPEG_PATH` | `ffmpeg` | ffmpeg executable/path. | `backend/app/config.py:57` |
| `FFPROBE_PATH` | `ffprobe` | ffprobe executable/path. | `backend/app/config.py:58` |
| `UPLOAD_MAX_BYTES` | `26214400` | 25 MB upload cap. | `backend/app/config.py:60` |
| `UPLOAD_MAX_DURATION_SECONDS` | `600` | 10-minute audio cap. | `backend/app/config.py:61` |
| `ALLOWED_UPLOAD_EXTENSIONS` | `wav,mp3,m4a,ogg,webm,txt,md` | Allowed upload extensions. | `backend/app/config.py:62-68` |
| `CHAT_MAX_MESSAGE_CHARS` | `2000` | Per-message cap. | `backend/app/config.py:74` |
| `INGEST_CHUNK_CHARS` | `2000` | Text chunk size for extraction. | `backend/app/config.py:70` |
| `INGEST_MAX_CHUNKS` | `12` | Maximum chunks per upload. | `backend/app/config.py:71` |
| `INGEST_CANDIDATES_PER_CHUNK` | `5` | Candidate memories requested per chunk. | `backend/app/config.py:72` |
| `TTS_BACKEND` | `stub` | `stub`, `remote`, or `disabled`. | `backend/app/config.py:77` |
| `TTS_SERVICE_URL` | `http://127.0.0.1:8100` | Separate TTS service URL. | `backend/app/config.py:78` |
| `TTS_SERVICE_TOKEN` | Operator-supplied secret; value omitted | Required when `TTS_BACKEND=remote`. | `backend/app/config.py:79` and `:96-97` |
| `TTS_TIMEOUT` | `60` | Remote TTS timeout. | `backend/app/config.py:80` |
| `CORS_ORIGINS` | Empty in sample; required in production | Comma-separated explicit browser origins. Wildcard is rejected in production. | `backend/.env.example:48-49`; `backend/app/config.py:38-39` |
| `HEALTH_TIMEOUT` | `2` | Health-check upstream timeout. | `backend/app/config.py:41` |
| `STORAGE_BACKEND` | `local` | `local` or `azure`. | `backend/app/config.py:83` |
| `AUDIO_STORAGE_DIR` | `./storage/audio` | Generated audio storage directory. | `backend/app/config.py:84` |
| `AZURE_STORAGE_CONNECTION_STRING` | Operator-supplied secret; value omitted | Azure Blob connection string. | `backend/app/config.py:85` |
| `AZURE_STORAGE_CONTAINER` | `mendaly` | Azure Blob container name. | `backend/app/config.py:86` |
| `MENDALY_RUN_OLLAMA_TESTS` | Unset by default | Enables optional real Ollama/Mem0 test. | `backend/tests/test_ollama_integration.py:16-17` |
| `MENDALY_RUN_STT_TESTS` | Unset by default | Enables optional real faster-whisper test. | `backend/tests/test_stt_integration.py:17-18` |

### 6.3 TTS server and deployment

| Variable | Example / default | Purpose | Ref |
|---|---|---|---|
| `ENV` | `production` in TTS server | Controls token guard. | `tts_server/app/config.py:9-10` |
| `TTS_SERVICE_TOKEN` | Operator-supplied secret; value omitted | Bearer token for `/synthesize`. Required in production. | `tts_server/app/config.py:12-23` |
| `TTS_ENGINE` | `transformers` in code, `omni_proxy` in GPU compose | Selects TTS backend. | `tts_server/app/config.py:29`; `docker-compose.gpu.yml:58` |
| `TTS_MODEL_ID` | `OpenMOSS-Team/MOSS-TTS-v1.5` | Transformers model ID. | `tts_server/app/config.py:32` |
| `TTS_DEVICE` | `cuda` | Transformers device. | `tts_server/app/config.py:33` |
| `TTS_DTYPE` | `bfloat16` | Transformers dtype. | `tts_server/app/config.py:34` |
| `OMNI_BASE_URL` | `http://127.0.0.1:8091` | OpenAI-compatible Omni endpoint. | `tts_server/app/config.py:37` |
| `OMNI_MODEL` | `OpenMOSS-Team/MOSS-TTS-Local-Transformer-v1.5` | Omni model name. | `tts_server/app/config.py:38` |
| `OMNI_REF_TEXT` | Empty | Reference text required by Local-Transformer model. | `tts_server/app/config.py:39` |
| `OMNI_TIMEOUT` | `300` | Omni request timeout. | `tts_server/app/config.py:40` |
| `MAX_TEXT_CHARS` | `5000` | Max synthesis text length. | `tts_server/app/config.py:42` |
| `MAX_REFERENCE_BYTES` | `25 * 1024 * 1024` | Max uploaded reference-audio size. | `tts_server/app/config.py:43` |
| `HF_HOME` | `/root/.cache/huggingface` in image | Hugging Face model cache path. | `tts_server/Dockerfile:20`; `docker-compose.gpu.yml:64` |

`docker-compose.yml` hardcodes several backend paths to `/data` at `:19-26`, so its values override matching settings in `backend/.env`. `docker-compose.gpu.yml` publishes Ollama and TTS ports on all host interfaces at `:15` and `:54`, relying on network security groups rather than application auth for Ollama.

## 7. Docker and deployment files

| File | Deployment role | Verified? |
|---|---|---|
| `backend/Dockerfile` | Python 3.14 slim image, ffmpeg, pinned requirements, non-root user, Uvicorn on 8000. | Written but not built in the audit environment. |
| `docker-compose.yml` | CPU backend VM: backend container, localhost port 8000, `mendaly-data` volume, healthcheck. | Written but not run. |
| `docker-compose.gpu.yml` | GPU host: Ollama, model pull job, TTS service, GPU reservations, model cache volume. | Written but not run. |
| `tts_server/Dockerfile` | CUDA runtime image for TTS, production env, Hugging Face cache, port 8100. | Written but not built; comments say transformer path was never run. |
| `DEPLOY.md` | Operator runbook for Azure for Students, budget alerts, VM/NSG, Caddy TLS, Blob Storage, secrets, backup, teardown, and verification. | Explicitly unverified; see `:17` and `:280-286`. |
| `MIGRATION_PLAN.md` | Future PostgreSQL plus pgvector migration plan. | Design only; see `:1-3`. |
| `backend/scripts/migrate_001_voice_columns.py` | Manual SQLite column migration. | Manual; not in startup or tests. |
| `backend/scripts/backfill_memories.py` | Manual Mem0 backfill from SQLite. | Manual; reruns can duplicate memories. |

Production startup guards are defined at `backend/app/config.py:88-103` and `tts_server/app/config.py:12-23`. They require explicit CORS origins, a JWT secret, and, for remote TTS, a TTS service token. `DEPLOY.md:95` warns that the public demo seed account must be deleted before exposure.

## 8. Dead, duplicate, suspicious, and unsure areas

Evidence commands used:

```text
git grep -n -F "screens/index" -- frontend
git grep -n -F "from './ConsentScreen" -- frontend
git grep -n -F "from './AddMemoriesScreen" -- frontend
git grep -n -F "from './ChatScreen" -- frontend
git grep -n -F "from './VoiceScreen" -- frontend
git grep -n -F "components/index" -- frontend
git grep -n -F "from './Button" -- frontend
git grep -n -F "from './Card" -- frontend
git grep -n -F "MendlyMark" -- frontend
git grep -n -F "ScreenHeader" -- frontend
git grep -n -F "UserAvatar" -- frontend
git grep -n -F "components/Icon" -- frontend
git grep -n -F "components/Input" -- frontend
git grep -n -F "components/Screen" -- frontend
git grep -n -F "useTheme" -- frontend/src/screens/VoiceConsentScreen.jsx
git grep -n -F "onPress" -- frontend/src/screens/SettingsScreen.jsx frontend/src/screens/ProfileScreens.jsx
git grep -n -F "generate_stream" -- backend
git grep -n -F "retrieve_memories" -- backend
git grep -n -F "PrivacyPrefs" -- backend
git grep -n -F "memory_service.delete" -- backend
git grep -n -F "delete_uri" -- backend
git grep -n -F "store_memories" -- backend
git grep -n -F "pauseUpload" -- frontend
git grep -n -F "messageAudioUrl" -- frontend
git grep -n -F "UPLOAD_CONSENT" -- frontend
git grep -n -F "initial(" -- frontend
git grep -n -F "/Icon" -- frontend/src
git grep -n -F "signOut" -- frontend
git grep -n -F "deleteAccount" -- frontend
git grep -n -F "owns_data_rights" -- frontend backend
git grep -n -F "acknowledges_ai_not_real_person" -- frontend backend
git grep -n -i -F "xtts"
git grep -n -i -F "tracker"
git grep -n -i -F "trackers"
git grep -n -i -F "storage/data.json"
git grep -n -i -F "mendaly.db.bak"
git ls-files "*/.env" ".env" "frontend/.env" "backend/.env"
git grep -n -F "TTS_ENGINE" -- tts_server docker-compose.gpu.yml DEPLOY.md
git grep -n -e "--engine" -- tts_server DEPLOY.md
```

Search results showed no tracked env files, no XTTS references, and no tracker modules. `storage/data.json` appears only in ignore rules and historical status-report text; the report says the old JSON mirror was removed at `MENDALY_BACKEND_STATUS_REPORT.md:696`.

### 8.1 Dead or likely-dead items

Dead/likely-dead count: **17** (9 files plus 8 symbols).

| Item | Evidence | Practical meaning |
|---|---|---|
| `frontend/src/screens/index.js` | Exports missing modules at `:2`, `:4`, `:5`, `:6`; `App.jsx:13-29` imports screen files directly. | Broken barrel; not used by active app. |
| `frontend/src/components/index.js` | Exports missing `./Button` and `./Card` at `:1-2`; no active import found. | Broken barrel; active UI is `ui.js`. |
| `frontend/src/components/Input.jsx` | Imports nonexistent `colors` and `radius` at `:3`; no active import found. | Broken legacy component. |
| `frontend/src/components/MendlyMark.jsx` | Imports nonexistent `P` at `:3`; no active import found. | Broken legacy component. |
| `frontend/src/components/Screen.jsx` | No active import found; `ui.js:13` provides active `Screen`. | Duplicate wrapper. |
| `frontend/src/components/ScreenHeader.jsx` | No active import found; `ui.js:25` provides active `Header`. | Duplicate header. |
| `frontend/src/components/UserAvatar.jsx` | Imports nonexistent `P` at `:3`; active avatar is `ui.js:174`. | Broken duplicate avatar. |
| `frontend/src/components/Icon.jsx` | Only self-definition and stale barrel export found; no active import found. | Likely unused icon set. |
| `ml/.gitkeep` | Empty file; model code lives in external services. | Intentional placeholder, not runtime code. |
| `AuthScreens.SplashScreen` | Defined at `AuthScreens.jsx:7`; active splash comes from `SplashScreen.jsx` via `App.jsx:14`. | Dead duplicate export. |
| `llm.generate_stream` | Defined at `services/llm.py:105`; only tests at `test_llm.py:73-89` call it. | Dead in production request path. |
| `persona_engine.retrieve_memories` | Defined at `persona_engine.py:9`; no other backend call found. | Backward-compatibility wrapper with no caller. |
| `schemas.PrivacyPrefs` | Defined at `schemas.py:67`; privacy route accepts raw dict at `routers/users.py:46`. | Unused schema. |
| `api.pauseUpload` | Defined at `api/index.js:140`; no call site found. Backend pause endpoint also not honored by ingest. | Unused client method. |
| `api.messageAudioUrl` | Defined at `api/index.js:169`; no call site found; chat screen hardcodes URL at `PersonaChatScreen.jsx:69`. | Unused helper. |
| `utils.initial` | Defined at `utils.js:18`; no call site found. | Unused helper. |
| `utils.UPLOAD_CONSENT` | Defined at `utils.js:30`; no call site found. | Unused consent constant. |

### 8.2 Broken, duplicate, and suspicious active code

| Area | Finding |
|---|---|
| `VoiceConsentScreen` | Broken: `useTheme()` is called at `frontend/src/screens/VoiceConsentScreen.jsx:10`, but the import block at `:1-5` does not import it. |
| Barrel indexes | `frontend/src/components/index.js` and `frontend/src/screens/index.js` are stale; active code bypasses them. |
| Duplicate abstractions | Active code uses `ui.js`; legacy `Screen.jsx`, `ScreenHeader.jsx`, and `UserAvatar.jsx` still exist. |
| Placeholder UI | Settings/logout/delete rows have no handlers at `SettingsScreen.jsx:24-45`, although `signOut` and `deleteAccount` exist at `AppContext.js:94-106`. |
| Placeholder alerts | Google, forgot-password, and Face ID buttons show “Not connected” alerts at `AuthScreens.jsx:108-112` and `:152-164`. |
| Export stub | `POST /users/:id/export` returns `true` only at `backend/app/routers/users.py:94-97`. |
| Seed account | `backend/app/seed.py:19-39` creates a fixed demo account on an empty DB, and `main.py:35` calls seeding on startup. `DEPLOY.md:95` says to delete it before exposure. |
| TTS eval docs | `DEPLOY.md:171` and `tts_server/scripts/tts_eval.py:6` mention `--engine`, but the parser at `tts_eval.py:32-37` has no such flag. |
| TTS engine defaults | Code default is `transformers` at `tts_server/app/config.py:29`; GPU compose default is `omni_proxy` at `docker-compose.gpu.yml:58`. |
| Historical status report | Sections 1-18 of `MENDALY_BACKEND_STATUS_REPORT.md` are historical and contradicted by §§19-25; read the roll-up at `:524-541` first. |

### 8.3 Unsure list

Unsure count: **20**. These are not proven dead; they need a product decision, a real deployment, or more user testing.

1. `UNSURE:` whether Azure Blob reference audio can be used for TTS: `deps.py:55-59` uses `os.path.exists()` on `raw_s3_uri`, while Azure uploads store keys at `routers/uploads.py:77-83`.
2. `UNSURE:` whether pause should cancel queued ingestion: pause is set at `routers/uploads.py:131-136`, but `services/ingest.py:143-205` never reads it.
3. `UNSURE:` whether `hideDates` should scrub already-approved IDs: it is applied to new rows at `routers/memories.py:39-68`, not existing rows.
4. `UNSURE:` whether `discard_rest` should delete newly added IDs: `routers/memories.py:73-93` computes `keep` before commit.
5. `UNSURE:` whether memory revocation should also delete from Mem0: `routers/memories.py:109-121` deletes only the SQL row.
6. `UNSURE:` whether account/persona deletion should call `memory.delete()` and remove `.status` files: current cleanup at `routers/users.py:58-91` and `routers/personas.py:87-106` does not.
7. `UNSURE:` whether `store_memories=False` should stop chat memory writes: background write at `routers/chat.py:196-200` does not check the flag.
8. `UNSURE:` whether audio download should require `voice_requested`: `routers/chat.py:78-103` does not check it, while status at `:116` does.
9. `UNSURE:` whether remote TTS output can be non-WAV: `services/tts.py:80-82` returns a reported format, but chat stores/streams `.wav` at `routers/chat.py:90-103`.
10. `UNSURE:` whether generated `.status` sidecars need cleanup: they are written at `routers/chat.py:57`, `:62`, and `:213`.
11. `UNSURE:` whether saved consent should be read on frontend boot: `ConsentSettingsScreen.jsx:8-13` always starts all-off, and no read API call was found.
12. `UNSURE:` whether boot restore should force `consentDone=true`: `AppContext.js:56-63` does this after validating the token.
13. `UNSURE:` whether upload consent flags should be sent to backend: `utils.js:29-33` defines them, but `api.uploadMemory` at `api/index.js:107-135` sends only `source_type` and file.
14. `UNSURE:` whether “Discard all” should call a backend endpoint: `AddMemoryScreens.jsx:354` only navigates away.
15. `UNSURE:` whether voice playback should use `api.messageAudioUrl`: `PersonaChatScreen.jsx:69` hardcodes the URL instead of using `api/index.js:169-170`.
16. `UNSURE:` whether persona management should expose delete/pause in the app: backend delete exists, but `PersonasScreen.jsx:18-38` has no such UI.
17. `UNSURE:` whether the TTS transformers path works on the intended GPU: docs say it was never run locally, and the Dockerfile comments at `:12` say so.
18. `UNSURE:` whether Omni proxy can reach vLLM from inside Docker: `OMNI_BASE_URL` is container loopback at `tts_server/app/config.py:37`, while deploy docs describe host-side serving.
19. `UNSURE:` whether Omni reference text is configured in production: `OMNI_REF_TEXT` is empty by default at `tts_server/app/config.py:39` but required by the chosen model.
20. `UNSURE:` whether GPU service ports are safe without NSG rules: compose publishes 11434 and 8100 at `docker-compose.gpu.yml:15` and `:54`, and Ollama has no auth.

## 9. “If I want to change X, edit Y” cheat sheet

| Goal | Edit here | Why |
|---|---|---|
| Change backend port exposed by Docker | `docker-compose.yml:14`, `backend/Dockerfile:38` | Compose binding and Uvicorn command. |
| Change backend env defaults | `backend/app/config.py:10-86` | Central settings loader. |
| Update sample env docs | `backend/.env.example` | Operator template. |
| Change CORS rules | `backend/app/config.py:34-39` and `DEPLOY.md:184-235` | Parsing and deployment instructions. |
| Change JWT lifetime | `backend/app/config.py:31` | Token expiry setting. |
| Change password hashing strength | `backend/app/security.py:10` | PBKDF2 iteration count. |
| Add or change an API route | `backend/app/routers/` plus `backend/app/main.py:37-42` | Router modules and registration. |
| Change signup/login response | `backend/app/routers/auth.py:13-47` | Token payload and endpoints. |
| Change DB schema | `backend/app/models.py` | SQLAlchemy models. |
| Ship a real DB migration | New script near `backend/scripts/migrate_001_voice_columns.py`; update `DEPLOY.md` | Current app uses `create_all()`, not Alembic. |
| Change chat prompt | `backend/app/persona_engine.py:14-36` | Builds system prompt from profile and memories. |
| Change Ollama model | `backend/.env.example:12`, `docker-compose.gpu.yml:42` | Backend setting and model pull job. |
| Change embedding model/dimension | `backend/app/config.py:48`, `backend/app/services/memory.py:66`, `MIGRATION_PLAN.md:68` | Model name, hardcoded dimension, migration rule. |
| Change memory retrieval behavior | `backend/app/services/memory.py:110-238` | Fallback, add, search, list, delete. |
| Change memory extraction prompt | `backend/app/services/ingest.py:28-82` | Candidate extraction prompt and parser. |
| Change upload size/type limits | `backend/app/config.py:60-68` | Backend validation constants. |
| Change STT model | `backend/.env.example:22-25`, `backend/app/services/stt.py:33-47` | Setting and lazy model loader. |
| Change TTS backend selection | `backend/app/config.py:77`, `tts_server/app/config.py:29` | Backend client and server engine. |
| Change TTS model | `tts_server/app/config.py:32-40` | Transformer/Omni model names. |
| Change TTS auth | `tts_server/app/main.py:36-41`, `backend/app/services/tts.py:67-73` | Server check and client header. |
| Change Azure Blob behavior | `backend/app/services/storage.py:116-198` | Azure storage adapter. |
| Change frontend API base URL | `frontend/src/api/index.js:7` | Single client base URL. |
| Add a frontend API call | `frontend/src/api/index.js:73-177` | Central endpoint map. |
| Change session storage keys | `frontend/src/api/index.js:9-41` | SecureStore keys and helpers. |
| Change navigation/routes | `frontend/App.jsx:147-214` | Route registration and gating. |
| Change app colors | `frontend/src/theme/palette.js` | Dark/light palettes. |
| Change spacing/radii | `frontend/src/theme/index.js:5-9` | Shared design tokens. |
| Change active UI primitives | `frontend/src/components/ui.js` | Main design system. |
| Change login/signup UI | `frontend/src/screens/AuthScreens.jsx:68-173` | Forms and placeholder buttons. |
| Change consent UI | `frontend/src/screens/ConsentSettingsScreen.jsx` | First-run toggles. |
| Change persona wizard | `frontend/src/screens/PersonaMakerScreens.jsx` | Four-step flow. |
| Change memory upload UI | `frontend/src/screens/AddMemoryScreens.jsx` | Source selection, recorder, polling, review. |
| Change chat voice polling | `frontend/src/screens/PersonaChatScreen.jsx:24-70` | Polling/playback logic. |
| Change voice consent copy | `frontend/src/constants/voiceConsent.js` | Central placeholder legal strings. |
| Change privacy/export UI | `frontend/src/screens/ProfileScreens.jsx:33-65` | Privacy screen. |
| Wire logout/delete buttons | `frontend/src/screens/SettingsScreen.jsx:38-45` + `frontend/src/context/AppContext.js:94-106` | UI plus existing actions. |
| Change deployment steps | `DEPLOY.md` | Main runbook. |
| Change future DB/vector migration | `MIGRATION_PLAN.md` | Design document. |
| Remove dead frontend files | Dead list in section 8.1 plus stale barrels | Use search evidence before deleting. |

## 10. Glossary

| Term | Plain meaning |
|---|---|
| API | A way for the frontend to ask the backend to do something over HTTP. |
| FastAPI | Python web framework used for the backend endpoints. |
| Router | A file that groups related endpoints, such as auth or chat. |
| Endpoint | A URL and HTTP method the backend accepts, such as `POST /auth/login`. |
| Pydantic schema | A Python definition of the shape of request JSON. |
| SQLAlchemy | Python library that maps Python classes to database tables. |
| ORM | “Object-relational mapper”; lets code use objects instead of raw SQL. |
| JWT | A signed token used to prove which user is calling the API. |
| Bearer token | The `Authorization: Bearer ...` header that carries a JWT or service token. |
| CORS | Browser rule that says which websites may call the backend. |
| Expo | Framework and tooling used to run the React Native app. |
| React Native | Toolkit for building mobile apps with JavaScript and React. |
| SecureStore | Encrypted phone storage used for the JWT and user record. |
| AsyncStorage | Simple phone storage used for the theme preference. |
| Provider | React wrapper that makes shared state available to child screens. |
| RAG | Retrieval-augmented generation: fetch relevant memories, then include them in the prompt. |
| Mem0 | Memory service that stores persona-scoped facts. |
| Chroma | Local vector database used by Mem0. |
| Embedding | A numeric representation of text used for similarity search. |
| Ollama | Local service that runs language models such as `qwen3:4b`. |
| LLM | Large language model; the text generator used for replies and extraction. |
| STT | Speech-to-text; converting audio into written text. |
| faster-whisper | Speech-to-text library used by the backend. |
| TTS | Text-to-speech; converting written text into audio. |
| MOSS-TTS | Voice cloning/synthesis model family used by the separate TTS service. |
| Omni proxy | TTS mode that forwards requests to an OpenAI-compatible vLLM-Omni endpoint. |
| Stub | A fake implementation used for local plumbing tests. |
| Blob storage | Azure service for storing files such as audio objects. |
| Healthcheck | A small request used by Docker or operators to see if a service is alive. |
| Migration | A controlled way to change database structure. |
| Backfill | Re-processing old data into a new store, such as SQLite memories into Mem0. |
| Barrel file | A file that re-exports many modules from one place. |
| Dead code | Code that exists but no active code path uses it. |
| NSG | Azure network security group; a firewall-like rule set. |
| Caddy | Web server used in the deploy plan to terminate HTTPS. |
