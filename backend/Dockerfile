# Mendaly backend — FastAPI + faster-whisper + Mem0/Chroma
# Python matches backend/requirements.txt (developed/tested on 3.14).
FROM python:3.14-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    ENV=development \
    UPLOAD_DIR=/data/uploads \
    AUDIO_STORAGE_DIR=/data/audio \
    CHROMA_PATH=/data/chroma \
    MEM0_HISTORY_PATH=/data/mem0_history.db \
    DATABASE_URL=sqlite:////data/mendaly.db \
    HF_HOME=/data/hf

RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY scripts ./scripts

RUN useradd --create-home appuser \
    && mkdir -p /data/uploads /data/audio /data/chroma /data/hf \
    && chown -R appuser:appuser /data /app
USER appuser

EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=6s --start-period=45s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health', timeout=5)" || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
