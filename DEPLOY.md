# DEPLOY.md — Mendaly production deployment (Azure)

Target topology:

```
                (HTTPS 80/443)
 Expo app ───────────────►  Azure Linux VM (CPU)          ┌─ Azure Blob Storage (uploads, audio)
                            Caddy → FastAPI backend  ─────┼─ SQLite on disk (/data/mendaly.db)
                                   │                      └─ Chroma + Mem0 history (/data)
                                   │ private IP, HTTP
                                   ▼
                          GPU host (Azure NC/NV or hourly GPU provider)
                          Ollama: qwen3:4b + nomic-embed-text :11434
                          tts_server (MOSS-TTS)                :8100
```

**Honesty box — what is NOT verified in this environment:** this machine has no Azure subscription, no GPU, and no network path to either. Every Azure/NVIDIA step below is written from vendor docs (Microsoft Learn, docs.ollama.com, PyTorch Hub, NVIDIA apt repo) but **nothing was executed**. The backend image was never built or booted; the GPU compose was never run. Treat the first deploy as a rehearsal and expect drift. **Do not put real personal data into this stack until §verify passes** (smoke tests in §11).

---

## 0. Prerequisites

- Azure account. **Azure for Students** (if eligible) has no credit card requirement but typically **$0 GPU quota** (see §8) — plan around it.
- A domain (or Azure-assigned DNS label) pointing at the backend VM for HTTPS.
- SSH key pair; your dev machine's public IP (for the SSH firewall rule).
- Local: `az` CLI, `docker` + `docker compose`, `git`.

## 1. Azure for Students + budget alert (do this FIRST)

1. Sign up for Azure for Students at the Azure Students page (search "Azure for Students" from portal.azure.com — portal → **Subscriptions** → pick your student subscription). You get ~$100 credit (amount varies by region/offer); it expires — note the end date.
2. **Budget alert:** portal → **Cost Management + Billing → Budgets → + Add**: amount e.g. `50`, reset monthly, alert thresholds at 50 %, 80 %, 100 % to your email. This is mandatory for a student subscription; an 8B-class GPU VM can burn $100 in a day.
3. Note your **subscription ID** and default **region** (pick one close to you with B-series quota; e.g. `centralindia`, `westeurope` — any with quota works, GPU is the constraint).

## 2. Backend VM (CPU)

1. Portal → **Virtual machines → Create**:
   - Image: **Ubuntu Server 24.04 LTS**
   - Size: `Standard_B2s` (2 vCPU, 4 GB) minimum; `B2ms` comfortable. (Backend + faster-whisper `small` int8 + Mem0/Chroma fit in 4–8 GB.)
   - Authentication: SSH public key; inbound ports: **22, 80, 443** (select None, we set NSG explicitly below).
   - Public IP: Standard, static is convenient.
2. NSG (Network security group) inbound rules for the backend VM — **only these**:
   | Priority | Source | Port | Purpose |
   |---|---|---|---|
   | 100 | Your IP/32 | 22 | SSH |
   | 110 | Any | 80 | HTTP (Caddy redirects to HTTPS / ACME) |
   | 120 | Any | 443 | HTTPS |
   | — | *rest* | *deny* | default |
3. Create/attach the NSG, disassociate nothing else; leave outbound open.
4. Note the VM's **private IP** (needed by the GPU host firewall rules).
5. SSH in and install Docker + Caddy:
   ```bash
   sudo apt update && sudo apt install -y docker.io docker-compose-v2 caddy
   sudo usermod -aG docker $USER && newgrp docker
   docker --version && docker compose version
   ```

## 3. DNS + HTTPS (Caddy)

1. Point your domain's A record at the VM's public IP (or use an Azure DNS label instead of a domain).
2. `/etc/caddy/Caddyfile`:
   ```caddyfile
   api.example.com {
       encode gzip
       reverse_proxy 127.0.0.1:8000
   }
   ```
   On a student sub without a domain, use the IP with `tls internal` and accept the self-signed cert on device (not recommended beyond testing).
3. `sudo systemctl reload caddy` — Caddy obtains and renews Let's Encrypt certs automatically; no cron needed. Verify from your laptop: `https://api.example.com/health` returns `{"status":...}`.
4. Point the Expo app at `https://api.example.com` (`EXPO_PUBLIC_API_URL` in `frontend/.env`).

## 4. Blob Storage (uploads + generated audio)

1. Portal → **Storage accounts → Create**: Standard performance, LRS redundancy, region = VM region, **public network access disabled** (only Microsoft/Azure services) — or "Enabled from selected virtual networks" and add the VM's VNet/subnet. Blob anonymous access: **Disabled**.
2. Create the container via CLI:
   ```bash
   az storage container create --name mendaly --connection-string "<conn-string>" --auth-mode key
   ```
   (Or portal → Containers → + Container → name `mendaly`, public access level = **Private**.)
3. Get the connection string: Storage account → **Access keys → Show** → key1 connection string. Keep it out of every repo and log.
4. On the backend VM these go into `backend/.env` (see §9): `STORAGE_BACKEND=azure`, `AZURE_STORAGE_CONNECTION_STRING=...`, `AZURE_STORAGE_CONTAINER=mendaly`.
5. Verify from the VM: `docker compose exec backend python -c "from app.services import storage; print(storage.get_storage().ping())"` → `ok`.

## 5. Deploy the backend

```bash
sudo mkdir -p /opt/mendaly && sudo chown $USER /opt/mendaly && cd /opt/mendaly
git clone <your-repo-url> mendaly && cd mendaly      # or scp -r the repo
cp backend/.env.example backend/.env
nano backend/.env      # fill in per §9 (JWT_SECRET!, CORS_ORIGINS, Blob, GPU host URLs)
docker compose up -d --build
docker compose logs -f backend   # watch: ffmpeg check, DB init, seed message
curl -s http://127.0.0.1:8000/health
```

- First boot seeds `test@mendaly.dev` / `test123` (dev convenience). **Before exposing to anyone: create your real account via `/auth/signup`, then delete the seed user** (`sqlite3 /data/mendaly.db "DELETE FROM users WHERE email='test@mendaly.dev';"` in a stopped backend, or delete via another admin account) — the seed credentials are public knowledge.
- Fresh deploys start with an empty DB at `/data/mendaly.db` inside the `mendaly-data` volume; `create_all` creates the schema (no migration runner yet — see `MIGRATION_PLAN.md`).
- The faster-whisper `small` model (~460 MB) downloads on **first transcription** into `/data/hf`. If you want it pre-warmed:
  `docker compose exec backend python -c "from faster_whisper import WhisperModel; WhisperModel('small', device='cpu', compute_type='int8')"`
  (or set `STT_MODEL=tiny`).

## 6. GPU host (Ollama + MOSS-TTS)

**Read §8 first — Azure for Students almost certainly has GPU quota = 0.**

### 6.1 VM

1. Portal → Virtual machines → Create — image Ubuntu 24.04 LTS; size a GPU SKU (see §8); Public IP **none** (only private IP; reach it via SSH bastion or VM connect through serial console, or give SSH a rule from your IP only).
2. Install driver + toolkit:
   ```bash
   nvidia-smi                      # must show your GPU + CUDA version before continuing
   sudo apt update && sudo apt install -y nvidia-driver-550-server ffmpeg
   sudo nvidia-smi
   # NVIDIA Container Toolkit (official apt repo)
   curl -fsSL https://nvidia.github.io/libnvidia-container/gpgkey | sudo gpg --dearmor -o /usr/share/keyrings/nvidia-container-toolkit-keyring.gpg
   curl -fsSL https://nvidia.github.io/libnvidia-container/stable/deb/nvidia-container-toolkit.list | sudo tee /etc/apt/sources.list.d/nvidia-container-toolkit.list
   sudo apt-get update && sudo apt-get install -y nvidia-container-toolkit
   sudo nvidia-ctk runtime configure --runtime=docker
   sudo systemctl restart docker
   docker run --rm --gpus all nvidia/cuda:12.6.3-base-ubuntu24.04 nvidia-smi   # GPU visible in Docker
   docker compose version
   ```
   (Any recent `nvidia/cuda:12.x-base-ubuntu24.04` tag works; `docker run ... nvidia-smi` inside the container is the pass/fail gate.)
3. NSG for the GPU VM — **only**:
   | Priority | Source | Port | Purpose |
   |---|---|---|---|
   | 100 | Your IP/32 | 22 | SSH |
   | 110 | Backend VM **private IP**/32 | 11434 | Ollama API |
   | 120 | Backend VM **private IP**/32 | 8100 | TTS API |
   | — | *rest* | *deny* | default |
   Do **not** add 80/443 or 0.0.0.0 rules. Ollama has no auth; it must be unreachable except from the backend.
4. Clone the repo to the GPU host:
   ```bash
   git clone <your-repo-url> mendaly && cd mendaly
   ```

### 6.2 Ollama (Qwen3-4B + nomic-embed-text)

```bash
docker compose -f docker-compose.gpu.yml up -d ollama ollama-pull
docker compose -f docker-compose.gpu.yml logs -f ollama-pull   # wait for: success / "pulling manifest"
docker exec mendaly-ollama ollama list     # expect qwen3:4b (~2.6 GB) and nomic-embed-text (~270 MB)
docker exec mendaly-ollama ollama run qwen3:4b "Say hello in one word."   # smoke test; check nvidia-smi for GPU use
docker exec mendaly-ollama ollama ps       # PROCESSOR column should read 100% GPU
```

Notes: qwen3:4b q4 is ~2.6 GB; the GPU also holds nomic-embed-text (small). `OLLAMA_NUM_PARALLEL=2` on the compose file is deliberate — 24 GB fits it; raise only with evidence. Model pulls persist in the `ollama` volume.

### 6.3 tts_server (MOSS-TTS) — deploy and **evaluate before wiring**

```bash
export TTS_SERVICE_TOKEN=$(openssl rand -hex 32)      # copy this — backend needs the same value
echo $TTS_SERVICE_TOKEN > /root/tts_service_token       # save it somewhere safe (chmod 600)
docker compose -f docker-compose.gpu.yml up -d tts-server
curl -s http://127.0.0.1:8100/health                    # {"status":"ok", ...}
```

**The default engine in the compose file is `omni_proxy`** (MOSS-TTS-Local-Transformer-v1.5 via vLLM-Omni — the documented path for 16–24 GB GPUs with Hindi). It requires vLLM-Omni running at `OMNI_BASE_URL` (default `http://127.0.0.1:8091`):

```bash
# vLLM-Omni (NOT containerized by us; run per the MOSS-TTS README)
git clone https://github.com/OpenMOSS/MOSS-TTS.git && cd MOSS-TTS && pip install -e .
# follow tts_server/README.md "3b" — serving recipe for Local-Transformer-v1.5
# Local-Transformer cloning NEEDS the transcript of your reference clip:
export OMNI_REF_TEXT="<exact transcript of the reference audio you will upload>"
```

Then:
```bash
cd /opt/mendaly/mendaly/tts_server
python scripts/tts_eval.py --reference /path/to/consented_reference.wav --out eval_out --language Hindi
# Listen to eval_out/*.wav. If quality is bad, try --engine transformers (see tts_server/README.md) or OMNI_MODEL.
```

**Until `tts_eval.py` output has been judged by ear, keep `TTS_BACKEND=stub` on the backend** (voice replies are then a placeholder tone). Switch the backend to `remote` only after the eval passes. The transformers engine (in-process 8B model, ~26 GB VRAM) does not fit 16–24 GB GPUs in practice — prefer `omni_proxy`. `TTS_ENGINE=mock` runs anywhere for plumbing tests only.

The tts_server container exposes only `/health` unauthenticated; `/synthesize` requires the bearer token (`TTS_SERVICE_TOKEN`), constant-time compared, and the NSG rules already block everyone except the backend VM.

### 6.4 What the backend VM talks to

On the backend VM: `OLLAMA_BASE_URL=http://<GPU-VM-private-IP>:11434`, `TTS_SERVICE_URL=http://<GPU-VM-private-IP>:8100`, `TTS_SERVICE_TOKEN=<the same token as §6.3>`, `TTS_BACKEND=remote` (after eval passes).

## 7. Env var tables

### Backend VM (`backend/.env` — `ENV=production`)

| Var | Required | Example / default | Purpose |
|---|---|---|---|
| `ENV` | yes | `production` | Enables production startup guards |
| `JWT_SECRET` | **yes** | `openssl rand -hex 32` | HS256 secret; startup refuses to run without it |
| `JWT_EXPIRE_MINUTES` | no | `60` | Access-token lifetime |
| `CORS_ORIGINS` | **yes (prod)** | `https://api.example.com` | Comma-separated; no wildcard allowed in prod |
| `DATABASE_URL` | no | `sqlite:////data/mendaly.db` (compose anchors it) | Env-configurable; see `MIGRATION_PLAN.md` for Postgres |
| `UPLOAD_DIR` | no | `/data/uploads` (compose) | Where local uploads land (unused when `STORAGE_BACKEND=azure`) |
| `STORAGE_BACKEND` | yes (prod) | `azure` | `local` or `azure` |
| `AUDIO_STORAGE_DIR` | no | `/data/audio` | Local backend scratch; also holds temp WAVs during ingest |
| `AZURE_STORAGE_CONNECTION_STRING` | yes if azure | from §4 | Blob connection string |
| `AZURE_STORAGE_CONTAINER` | no | `mendaly` | Blob container name |
| `OLLAMA_BASE_URL` | **yes** | `http://10.0.0.4:11434` | GPU host private IP — **not public, not localhost** |
| `OLLAMA_MODEL` | no | `qwen3:4b` | Chat/extraction model |
| `OLLAMA_TIMEOUT` | no | `90` | Seconds per Ollama call |
| `MEM0_LLM_MODEL` / `MEM0_EMBEDDER_MODEL` | no | `qwen3:4b` / `nomic-embed-text` | Mem0 models (must exist on the GPU host) |
| `CHROMA_PATH` | no | `/data/chroma` | Mem0/Chroma persistent dir |
| `MEM0_HISTORY_PATH` | no | `/data/mem0_history.db` | Mem0 history DB |
| `STT_MODEL` | no | `small` | faster-whisper model (`tiny` if RAM/CPU constrained) |
| `STT_DEVICE` / `STT_COMPUTE_TYPE` | no | `cpu` / `int8` | CPU by design |
| `STT_LANGUAGE` | no | *(empty)* | e.g. `hi`, `en`; empty = auto-detect |
| `FFMPEG_PATH` / `FFPROBE_PATH` | no | `ffmpeg` / `ffprobe` | Baked into the image |
| `UPLOAD_MAX_BYTES` | no | `26214400` | 25 MB upload cap |
| `UPLOAD_MAX_DURATION_SECONDS` | no | `600` | Audio duration cap |
| `ALLOWED_UPLOAD_EXTENSIONS` | no | `wav,mp3,m4a,ogg,webm,txt,md` | Allow-list |
| `INGEST_*` | no | see `.env.example` | Chunking knobs |
| `CHAT_MAX_MESSAGE_CHARS` | no | `2000` | Chat text cap (413 beyond it) |
| `TTS_BACKEND` | yes | `remote` | `stub` until §6.3 eval passes, then `remote` |
| `TTS_SERVICE_URL` | yes if remote | `http://10.0.0.4:8100` | tts_server private URL |
| `TTS_SERVICE_TOKEN` | yes if remote | token from §6.3 | **must match GPU host** |
| `TTS_TIMEOUT` | no | `60` | Seconds per synthesis |
| `HEALTH_TIMEOUT` | no | `2` | Health-check upstream timeout |
| `HF_HOME` | no | `/data/hf` (image) | faster-whisper model cache |

`DEV_AUTH_BYPASS` is **not supported** — production startup refuses it.

### GPU host (shell/.env next to `docker-compose.gpu.yml`)

| Var | Required | Example | Purpose |
|---|---|---|---|
| `TTS_SERVICE_TOKEN` | **yes** | `openssl rand -hex 32` | Same value as the backend |
| `TTS_ENGINE` | no | `omni_proxy` | `omni_proxy` (recommended) / `transformers` / `mock` |
| `OMNI_BASE_URL` | yes if omni_proxy | `http://127.0.0.1:8091` | vLLM-Omni endpoint |
| `OMNI_MODEL` | no | `OpenMOSS-Team/MOSS-TTS-Local-Transformer-v1.5` | Checkpoint name per the vLLM-Omni recipe |
| `OMNI_REF_TEXT` | yes if cloning | transcript of the reference clip | Local-Transformer requires it |
| `OMNI_TIMEOUT` | no | `300` | Seconds |
| `TTS_MODEL_ID` | if transformers | `OpenMOSS-Team/MOSS-TTS-v1.5` | 8B; needs ~26 GB VRAM |
| `TTS_DEVICE` / `TTS_DTYPE` | no | `cuda` / `bfloat16` | transformers engine |
| `MAX_TEXT_CHARS` / `MAX_REFERENCE_BYTES` | no | `5000` / `26214400` | tts_server limits |
| Ollama (compose-set) | — | `OLLAMA_KEEP_ALIVE=30m`, `OLLAMA_MAX_LOADED_MODELS=2`, `OLLAMA_NUM_PARALLEL=2` | Already in `docker-compose.gpu.yml` |

## 8. GPU quota reality check (Azure for Students)

Students almost always get **0 quota for GPU (NC/ND/NV) SKUs**, in every region, and Azure does not hand out quota on request for a $0-quota offer. Check yourself:

1. Portal → search **"Subscriptions" → your subscription → Usage + quotas** → filter **Family: GPU** (a.k.a. "NV family vCPUs" / "NC family vCPUs") → shows `0 / 0 vCPUs`.
2. If any quota exists, create the VM in **that** region with that SKU. If not, proceed with a fallback:
   - **Fallback A — hourly GPU provider**: any reputable rented-GPU provider (e.g. a host offering an A10/L4 hourly VM) works — the GPU host is just Ubuntu + Docker; follow §6 verbatim on it. Keep it private; only firewall 11434/8100 to the backend VM.
   - **Fallback B — API-hosted LLM/TTS**: run Ollama-compatible endpoints elsewhere and point `OLLAMA_BASE_URL` at them; TTS stays `disabled` or `stub`. Quality of Hindi TTS will drop; be honest about it in demos.
   - **Fallback C — CPU-only rehearsal**: `TTS_BACKEND=stub`, `STT_MODEL=tiny`, accept slow LLM replies; use this to validate the entire deploy path once.
3. Also confirm: the student credit has **not** expired, and set the §1 budget alert to an amount you actually care about.

## 9. Backup & restore

```bash
# Backup (backend VM; run nightly via cron)
docker compose stop backend
docker run --rm -v mendaly_mendaly-data:/data -v /opt/backups:/out alpine sh -c \
  "sqlite3 /data/mendaly.db ".backup /out/mendaly-$(date +%F).db" && \
   tar czf /out/chroma-$(date +%F).tar.gz -C /data chroma mem0_history.db"
# Blob backup (azcopy — install first; NOT run in this environment)
azcopy copy "https://<account>.blob.core.windows.net/mendaly" "/opt/backups/blob-$(date +%F)" --recursive
docker compose start backend
```

- **Blob** holds uploads/audio; **`/data/mendaly.db`** holds everything else (with Mem0 re-creatable via `scripts/backfill_memories.py`).
- Restore: stop backend → replace `/data/mendaly.db` with the backup → untar chroma → `docker compose start backend` → health check. Blob: `azcopy copy /opt/backups/blob-* "https://<account>.blob.core.windows.net/mendaly" --recursive --overwrite=ifSourceNewer`.
- Keep the `.env` (with `JWT_SECRET`) out of the backup folder; store secrets in a password manager.

## 10. Teardown / cost hygiene

- Stop (do not delete) the backend VM when idle; deallocate the GPU host when not demoing — an A10-class VM running 24/7 will exhaust any student credit.
- `docker compose down` does not delete volumes; add `-v` only when you mean it.

## 11. Post-deploy verification checklist

1. `curl -s https://<api>/health` → `{"status":"ok","checks":{database:ok, ollama:ok, tts:ok, ...}}` (any `degraded` = fix before onboarding users).
2. Signup → login → create persona → upload a **.txt** memory → poll to `ready` → approve 1 candidate → chat (LLM reachable, memory recalled in reply).
3. Upload a 30 s Hindi **.wav** → poll → `ready` with candidates. (Requires ffmpeg — baked into the image.)
4. Enable voice on persona + consent → chat with `voice:true` → play button appears (after §6.3 passes with the real token; with `stub` this exercises the full plumbing with a tone).
5. Delete the test upload/persona → confirm via `az storage blob list` the blobs are gone (or local disk under `/data/audio`).
6. Negative checks: unauthenticated `/users/me` → 401; second user cannot see the first user's persona → 404.
7. `ENV=production` smoke: confirm startup refuses with missing `JWT_SECRET` / wildcard CORS / `DEV_AUTH_BYPASS=true` (each should exit with `RuntimeError` on boot logs).

## 12. What stays unverified until you run this

- The Docker images (`docker compose build` never ran here — the python:3.14-slim and pytorch base images resolve on Docker Hub as of Nov 2026, but the builds were not executed).
- All Azure-side steps (portal, NSG, Caddy, Blob, az storage / azcopy commands) — written from Microsoft docs, never run.
- GPU path end-to-end (Ollama pulls via compose, `/health` from the tts_server, MOSS synthesis quality, `tts_eval.py`).
- The backup/restore procedure.
- `docker-compose.gpu.yml` ports are reachable only per §6.1 NSG — verify with `curl http://<gpu-private-ip>:11434/api/tags` **from the backend VM only**.
