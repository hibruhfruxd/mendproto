# Mendaly MOSS-TTS server — GPU host
# Base image ships Python 3.12 on CUDA 12.8; host needs NVIDIA driver +
# NVIDIA Container Toolkit (see DEPLOY.md).
#
# Contains the FastAPI wrapper only. The synthesis engine is selected via
# TTS_ENGINE:
#   omni_proxy   — forward to a vLLM-Omni/SGLang-Omni endpoint (recommended
#                  for 16-24 GB GPUs; run vLLM-Omni separately, see
#                  tts_server/README.md). tts_server needs no extra deps.
#   transformers — in-process MOSS-TTS via the official HF quick-start code.
#                  This image also installs torch+transformers so that path
#                  can work, but it has NEVER been run (no GPU here).
#   mock         — tone output for plumbing tests; never for production.
FROM pytorch/pytorch:2.9.1-cuda12.8-cudnn9-runtime

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    ENV=production \
    HF_HOME=/root/.cache/huggingface

WORKDIR /app

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt \
    && pip install --no-cache-dir transformers==5.23.0

COPY app ./app
COPY scripts ./scripts

EXPOSE 8100

HEALTHCHECK --interval=30s --timeout=6s --start-period=30s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8100/health', timeout=5)" || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8100"]
