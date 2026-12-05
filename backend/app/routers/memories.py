from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from ..database import get_db
from ..deps import get_current_user, get_owned_persona_or_404
from ..models import ConsentSetting, EnhancedTextMemory, Persona, User
from ..schemas import ApproveMemoriesRequest
from ..serializers import memory_out
from ..services import memory as memory_service

router = APIRouter(tags=["memories"])


def _scope(db, user_id: str):
    return db.query(EnhancedTextMemory).join(Persona, Persona.persona_id == EnhancedTextMemory.persona_id).filter(Persona.user_id == user_id)


@router.get("/users/{user_id}/memories")
def list_memories(user_id: str, persona_id: str | None = None, q: str | None = Query(None), memory_type: str | None = None, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    if user_id != current_user.user_id: raise HTTPException(status_code=404, detail="User not found")
    if q:
        # semantic search, optionally persona-scoped
        if persona_id:
            get_owned_persona_or_404(db, persona_id, current_user)
            return memory_service.search(persona_id, q, limit=20, db=db)
        # search across user personas
        rows = []
        for p in db.query(Persona).filter(Persona.user_id == user_id).all():
            rows.extend(memory_service.search(p.persona_id, q, limit=10, db=db))
        return rows[:20]
    query = _scope(db, user_id).filter(EnhancedTextMemory.approved_for_llm_training.is_(True))
    if persona_id: query = query.filter(EnhancedTextMemory.persona_id == persona_id)
    if memory_type: query = query.filter(EnhancedTextMemory.memory_type == memory_type)
    rows = query.order_by(EnhancedTextMemory.approved_at.desc()).all()
    return [memory_out(m) for m in rows]


@router.get("/memories/{memory_id}")
def get_memory(memory_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    m = _scope(db, current_user.user_id).filter(EnhancedTextMemory.memory_id == memory_id).first()
    if not m: raise HTTPException(status_code=404, detail="Memory not found")
    return memory_out(m)


@router.post("/personas/{persona_id}/memories/approve")
def approve_memories(persona_id: str, payload: ApproveMemoriesRequest, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    get_owned_persona_or_404(db, persona_id, current_user)
    consent = db.query(ConsentSetting).filter(ConsentSetting.user_id == current_user.user_id).first()
    if consent is not None and not consent.store_memories:
        raise HTTPException(status_code=403, detail="Memory storage is disabled by consent settings")
    options = payload.options or {}
    def scrub(text):
        if not text: return text
        if options.get("hideDates"):
            import re
            text = re.sub(r"\b\d{1,4}[-/]\d{1,2}([-/]\d{1,4})?\b", "[date hidden]", text)
        return text
    approved = []
    from datetime import datetime, timezone
    now = datetime.now(timezone.utc)
    for item in payload.items:
        if item.memory_id:
            m = db.query(EnhancedTextMemory).filter(EnhancedTextMemory.memory_id == item.memory_id, EnhancedTextMemory.persona_id == persona_id).first()
            if not m: continue
            m.approved_for_llm_training = True; m.approved_at = now
            if item.title: m.title = m.context_prompt = scrub(item.title)
            if item.persona_response: m.content = m.persona_response = scrub(item.persona_response)
            approved.append(m)
        else:
            m = EnhancedTextMemory(persona_id=persona_id, user_id=current_user.user_id, source_type=item.source_type, title=scrub(item.title), content=scrub(item.persona_response), context_prompt=scrub(item.title), persona_response=scrub(item.persona_response), memory_type=item.source_type, approved_for_llm_training=True, approved_at=now)
            db.add(m); approved.append(m)
    if options.get("discard_rest"):
        keep = {m.memory_id for m in approved if getattr(m, "memory_id", None)}
        upload_ids_touched = {m.upload_id for m in approved if m.upload_id}
        for m in db.query(EnhancedTextMemory).filter(EnhancedTextMemory.persona_id==persona_id, EnhancedTextMemory.approved_for_llm_training.is_(False), EnhancedTextMemory.upload_id.isnot(None)).all():
            if m.upload_id in upload_ids_touched and m.memory_id not in keep:
                db.delete(m)
    db.commit()
    for m in approved: db.refresh(m)
    for m in approved:
        text = f"{m.title or m.context_prompt or ''}\n{m.content or m.persona_response or ''}".strip()
        if text:
            try: memory_service.add(persona_id, text, metadata={"memory_id": m.memory_id, "user_id": current_user.user_id})
            except Exception: pass
    return [memory_out(m) for m in approved]


@router.delete("/memories/{memory_id}")
def revoke_memory(memory_id: str, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    m = _scope(db, current_user.user_id).filter(EnhancedTextMemory.memory_id == memory_id).first()
    if not m: raise HTTPException(status_code=404, detail="Memory not found")
    pid = m.persona_id
    db.delete(m)
    db.commit()
    try: memory_service.delete(pid, memory_id)
    except Exception: pass
    return {"ok": True}

@router.post("/api/memory/rebuild-index")
def rebuild_memory_index(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    personas = db.query(Persona).filter(Persona.user_id == current_user.user_id).all()
    rebuilt = 0
    errors = []
    for p in personas:
        rows = db.query(EnhancedTextMemory).filter(EnhancedTextMemory.persona_id == p.persona_id, EnhancedTextMemory.approved_for_llm_training.is_(True)).all()
        for m in rows:
            text = f"{m.title or m.context_prompt or ''}\n{m.content or m.persona_response or ''}".strip()
            if not text:
                continue
            try:
                ok = memory_service.add(p.persona_id, text, metadata={"memory_id": m.memory_id, "user_id": current_user.user_id, "title": m.title or m.context_prompt})
                meta = dict(m.metadata_json or {})
                meta["chroma_indexed"] = bool(ok)
                if not ok:
                    meta["chroma_index_error"] = "memory_service.add returned False"
                else:
                    meta.pop("chroma_index_error", None)
                m.metadata_json = meta
                if ok:
                    rebuilt += 1
            except Exception as e:
                meta = dict(m.metadata_json or {})
                meta["chroma_indexed"] = False
                meta["chroma_index_error"] = str(e)[:500]
                m.metadata_json = meta
                errors.append({"memory_id": m.memory_id, "error": str(e)[:200]})
        try:
            db.commit()
        except Exception:
            db.rollback()
    return {"ok": True, "rebuilt": rebuilt, "errors": errors[:50]}
