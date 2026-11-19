from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .database import init_db
from .routers import auth, chat, memories, personas, uploads, users
from .seed import seed_if_empty

app = FastAPI(title="Mendaly API", version="0.2.0")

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
