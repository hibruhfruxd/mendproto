from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from . import jsonstore
from .config import JSON_STORE_PATH
from .database import init_db
from .routers import auth, chat, memories, personas, uploads, users
from .seed import seed_if_empty

app = FastAPI(title="Mendaly API", version="0.1.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

init_db()
if not jsonstore.import_store():
    jsonstore.export_store()
seed_if_empty()
jsonstore.export_store()


@app.middleware("http")
async def sync_json_store(request, call_next):
    response = await call_next(request)
    if request.method in {"POST", "PUT", "PATCH", "DELETE"} and response.status_code < 400:
        try:
            jsonstore.export_store()
        except Exception:
            pass
    return response

app.include_router(auth.router)
app.include_router(users.router)
app.include_router(personas.router)
app.include_router(memories.router)
app.include_router(uploads.router)
app.include_router(chat.router)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/admin/export")
def admin_export():
    jsonstore.export_store()
    return {"ok": True, "path": str(JSON_STORE_PATH)}


@app.post("/admin/import")
def admin_import():
    imported = jsonstore.import_store()
    return {"ok": imported}
