from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session
from ..database import get_db
from ..deps import get_current_user
from ..services.backup import backup, reconcile, restore

router = APIRouter(prefix="/api/admin", tags=["admin"])

class RestoreBody(BaseModel):
    path: str
    force: bool = False
    confirm: str | None = None

def _require_admin(user):
    # Minimal safeguard: only the first/owner account should be used in local installs.
    # Replace with explicit role/allowlist before exposing beyond localhost.
    if not user or not getattr(user, "email", None):
        raise HTTPException(status_code=403, detail="Admin access required")
    return user

@router.post("/backup")
def create_backup(current_user=Depends(get_current_user)):
    _require_admin(current_user)
    path = backup()
    return {"ok": True, "path": str(path)}

@router.post("/restore")
def restore_backup(body: RestoreBody, current_user=Depends(get_current_user)):
    _require_admin(current_user)
    try:
        return restore(body.path, force=body.force, confirm=body.confirm)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

@router.get("/reconcile")
def reconcile_storage(db: Session = Depends(get_db), current_user=Depends(get_current_user)):
    _require_admin(current_user)
    return reconcile(db)
