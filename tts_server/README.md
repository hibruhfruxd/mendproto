# Mendaly TTS Server (MOSS-TTS)

Standalone GPU service for voice cloning. The Mendaly backend
(`backend/app/services/tts.py`) talks to it over HTTP. It is **never**
imported by the backend and must **not** run on the dev laptop's RTX 2050
(4 GB) — run it on a rented GPU VM (Azure or similar).

## What it does

`POST /synthesize` — multipart form: `text`, `language` (optional),
`reference_audio` (file). Bearer-token protected. Returns `audio/wav`.

`GET /health` — unauthenticated liveness/engine info.

## Model choice (verified against official sources, Nov 2026)

The MOSS-TTS family (OpenMOSS-Team, apache-2.0):

| Variant | Size | Languages | Fit |
|---|---|---|---|
| **MOSS-TTS-Local-Transformer-v1.5** | Qwen3-4B backbone + ~2B codec ≈ 12 GB | **31 incl. Hindi (hi) + English (en)** | **Recommended for 16-24 GB** (e.g. Azure A10 24 GB). 48 kHz stereo, native streaming |
| MOSS-TTS-Realtime | 1.7B (~6 GB + ~8 GB codec, A10G 24 GB official recipe) | base family coverage; **Hindi unverified** | Low-latency streaming option; quality check first |
| MOSS-TTS-v1.5 (flagship) | 8B (~18 GB talker BF16 + ~8 GB codec) | 31 incl. Hindi | Needs ≥ 40-80 GB (official recipe: H100 80 GB). Not for 16-24 GB unless GGUF `low_memory` staged loading works — **unverified** |
| MOSS-TTS-GGUF + llama.cpp | quantized | same | Staged `low_memory: true` loading documented for limited VRAM — **install steps unverified** |

**Picked for 16-24 GB with Hindi support: MOSS-TTS-Local-Transformer-v1.5**
via vLLM-Omni / SGLang-Omni (`omni_proxy` engine). The `transformers`
engine ships the official MOSS-TTS-v1.5 (8B) quick-start code, which is
the only loading path we have verbatim from the official model card.

### Engines (`TTS_ENGINE`)

| Engine | Use |
|---|---|
| `omni_proxy` | Forward to vLLM-Omni/SGLang-Omni's OpenAI-compatible `/v1/audio/speech` (needs reference transcript via `OMNI_REF_TEXT` for Local-Transformer-v1.5) |
| `transformers` | In-process MOSS-TTS-v1.5 via the official HF quick-start code (default in code; heavier) |
| `mock` | Generated tone; for dev plumbing and tests |

## Honest verification status

- The `transformers` engine is a **verbatim transcription of the official
  MOSS-TTS-v1.5 Hugging Face quick-start code** (`processor.build_user_message(..., reference=[...])`,
  `AutoProcessor` / `AutoModel` with `trust_remote_code=True`,
  `processor.decode(outputs)`, `torchaudio.save`). It has **not been
  executed** — this dev laptop has no suitable GPU and no checkpoints.
- The `omni_proxy` path is written from the official vLLM recipe
  (`recipes/OpenMOSS/MOSS-TTS.md` in vLLM-Omni) — `ref_audio` argument
  and `/v1/audio/speech` shape are taken from there. **Also not executed here.**
- Language-tag names passed to the API follow the HF card (`language="French"`,
  `language="Hindi"`). Code-switching (Hinglish) is a documented v1.5
  capability ("code-switched synthesis as first-class capabilities").
- Install steps below are taken from the official model card and vLLM-Omni
  recipe. **Nothing here was run on a GPU.** Run `scripts/tts_eval.py`
  first and judge by ear before wiring your app's voice replies.

## Deploy on an Azure GPU VM (A10 24 GB example)

```bash
# 1. VM: Ubuntu 22.04, Standard_NV36ads_A10_v5 (A10 24GB) or similar, CUDA 12.8 drivers
sudo apt update && sudo apt install -y nvidia-driver-550-server ffmpeg

# 2. Python 3.12 venv
conda create -n moss-tts python=3.12 -y
conda activate moss-tts

# 3. MOSS-TTS (transformers engine) — official instructions
git clone https://github.com/OpenMOSS/MOSS-TTS.git
cd MOSS-TTS
pip install --extra-index-url https://download.pytorch.org/whl/cu128 -e .
cd ..

# 3b. OR vLLM-Omni / SGLang-Omni (omni_proxy engine) — official recipe
uv venv && source .venv/bin/activate
uv pip install git+github.com/vllm-project/vllm-omni.git
# Local-Transformer-v1.5 serving (vLLM-Omni recipe lists this checkpoint):
#   vllm serve OpenMOSS-Team/MOSS-TTS-Local-Transformer-v1.5 --omni --port 8091
# (Exact checkpoint name/serving for Local-Transformer-v1.5 per the vLLM-Omni
#  recipes — confirm on the VM; we could not execute it here.)

# 4. This server
git clone <your-fork-or-copy>/tts_server && cd tts_server
pip install -r requirements.txt
export TTS_SERVICE_TOKEN=$(openssl rand -hex 32)     # match the backend's TTS_SERVICE_TOKEN
export TTS_ENGINE=transformers                        # or omni_proxy
# transformers engine knobs:
export TTS_MODEL_ID=OpenMOSS-Team/MOSS-TTS-v1.5
export TTS_DEVICE=cuda
# omni_proxy engine knobs:
# export OMNI_BASE_URL=http://127.0.0.1:8091
# export OMNI_MODEL=OpenMOSS-Team/MOSS-TTS-Local-Transformer-v1.5
# export OMNI_REF_TEXT="<exact transcript of your reference clip>"   # required for Local-Transformer-v1.5 cloning

# 5. Run
uvicorn app.main:app --host 0.0.0.0 --port 8100

# 6. Lock down: NSG — allow 8100 only from the backend's IP; prefer private VNet/link
```

Then on the backend VM set:
`TTS_BACKEND=remote`, `TTS_SERVICE_URL=http://<tts-vm-private-ip>:8100`,
`TTS_SERVICE_TOKEN=<same token>`, `TTS_TIMEOUT=60`.

## Evaluate quality before shipping

```bash
python scripts/tts_eval.py --reference my_reference.wav --out eval_out
```

Writes `eval_out/{en_1..3, hi_1..3, hinglish_1..2}.wav` rendered in the
reference voice. If Hinglish output is weak, try `language="Hindi"` (already
the tag used for the Hinglish sentences) and compare.

## Security notes

- `/synthesize` requires `Authorization: Bearer $TTS_SERVICE_TOKEN`
  (constant-time compare). Keep the token in the backend's secret store.
- The backend never sends arbitrary file *paths* — only bytes of files it
  found under its own upload storage for the requesting user/persona.
- The service holds the model in memory; do not expose it publicly without
  the token and an NSG/private network.

## Tests (local, no GPU)

```bash
python -m pytest tests -v          # engine is mocked
TTS_ENGINE=mock uvicorn app.main:app --port 8100
```
