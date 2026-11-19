import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import config
from .database import init_db
from .routers import auth, chat, memories, personas, uploads, users
from .seed import seed_if_empty
from .services import stt

logger = logging.getLogger("mendaly.main")

app = FastAPI(title="Mendaly API", version="0.3.0")

if not stt.ffmpeg_available():
    logger.error(
        "ffmpeg not found on PATH (checked FFMPEG_PATH=%s). Audio uploads will fail "
        "with a clear error; install ffmpeg or set FFMPEG_PATH.",
        config.FFMPEG_PATH,
    )

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

init_db()
seed_if_empty()

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(personas.router)
app.include_router(memories.router)
app.include_router(uploads.router)
app.include_router(chat.router)


@app.get("/health")
def health():
    return {"status": "ok"}
