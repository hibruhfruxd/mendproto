from __future__ import annotations
import os, json, shutil, sys, wave
from pathlib import Path
import pytest
from fastapi.testclient import TestClient

def _wav_bytes():
    import io
    buf=io.BytesIO()
    with wave.open(buf,'wb') as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(16000); wf.writeframes(b"\x00\x00"*16000)
    return buf.getvalue()

def test_end_to_end_memory_lifecycle(monkeypatch, tmp_path):
    # isolated env
    db = tmp_path/"app.db"; storage=tmp_path/"storage"; chroma=tmp_path/"chroma"
    os.environ["DATABASE_URL"]=f"sqlite:///{db.as_posix()}"
    os.environ["STORAGE_DIR"]=str(storage); os.environ["AUDIO_STORAGE_DIR"]=str(storage/"audio")
    os.environ["CHROMA_PATH"]=str(chroma); os.environ["MEM0_HISTORY_PATH"]=str(tmp_path/"mem0.db")
    os.environ["ENV"]="development"; os.environ["JWT_SECRET"]="test-secret"
    for k in list(sys.modules.keys()):
        if k=="app" or k.startswith("app."): sys.modules.pop(k)
    from app.database import init_db, SessionLocal
    from app.main import app
    from app.services import memory as memory_service
    init_db(); memory_service.reset_mem0_for_tests()
    # fake vector index in-memory but scoped by persona
    index={}
    def fake_add(persona_id, text, metadata=None):
        mid=(metadata or {}).get("memory_id") or f"m_{len(index)+1}"
        index.setdefault(persona_id,{})[mid]={"text":text,"metadata":metadata or {}}
        return True
    def fake_search(persona_id, query, limit=5, db=None):
        items=[]
        for mid,v in index.get(persona_id,{}).items():
            if query.lower() in v["text"].lower():
                items.append({"memory_id":mid,"title":(v["metadata"] or {}).get("title"),"text":v["text"],"score":1.0,"source":"mem0"})
        return items[:limit]
    def fake_delete(persona_id, memory_id):
        index.get(persona_id,{}).pop(memory_id,None); return True
    monkeypatch.setattr(memory_service,"add",fake_add)
    monkeypatch.setattr(memory_service,"search",fake_search)
    monkeypatch.setattr(memory_service,"delete",fake_delete)

    client=TestClient(app)
    # signup/login
    s=client.post("/auth/signup", json={"fullName":"Ana","email":"ana@test.dev","password":"pw123456"})
    assert s.status_code==200
    token=s.json()["access_token"]; uid=s.json()["user_id"]
    h={"Authorization":f"Bearer {token}"}
    # persona
    p=client.post(f"/users/{uid}/personas", json={"draft":{"name":"Mum","relationship":"mother"},"consent":{"owns_data_rights":True,"acknowledges_ai_not_real_person":True}}, headers=h)
    assert p.status_code==201
    pid=p.json()["persona_id"]

    # upload audio
    wav=_wav_bytes()
    up=client.post("/api/audio/upload", headers=h, data={"persona_id":pid,"transcribe":"false"}, files={"file":("note.wav",wav,"audio/wav")})
    assert up.status_code==200
    audio=up.json(); aid=audio["id"]
    assert Path(audio["file_path"]).exists()

    # simulate transcription failure: original audio survives
    from app.models import AudioRecord
    dbs=SessionLocal(); r=dbs.query(AudioRecord).filter(AudioRecord.id==aid).first(); r.transcription_status="failed"; r.transcript=None; dbs.commit(); dbs.close()
    assert Path(audio["file_path"]).exists()
    st=client.get(f"/api/audio/{aid}", headers=h).json(); assert st["transcription_status"]=="failed"

    # retry transcription success
    from app.routers import audio as audio_router
    monkeypatch.setattr(audio_router.stt,"convert_to_wav16k",lambda src,dst: shutil.copyfile(src,dst))
    monkeypatch.setattr(audio_router.stt,"transcribe",lambda pth: {"text":"Mom loved garden tomatoes"})
    rt=client.post(f"/api/audio/{aid}/transcribe", headers=h)
    assert rt.status_code==200
    assert client.get(f"/api/audio/{aid}/transcript", headers=h).json()["transcription_status"]=="completed"

    # create memory and verify SQLite persistence + index
    mem=client.post(f"/personas/{pid}/memories/approve", headers=h, json={"items":[{"title":"Garden","persona_response":"Mom loved garden tomatoes","source_type":"audio"}],"options":{}})
    assert mem.status_code==200
    mid=mem.json()[0]["memory_id"]
    dbs=SessionLocal()
    from app.models import EnhancedTextMemory
    row=dbs.query(EnhancedTextMemory).filter(EnhancedTextMemory.memory_id==mid).first(); assert row is not None; dbs.close()
    sr=client.get(f"/users/{uid}/memories", params={"q":"tomatoes","persona_id":pid}, headers=h)
    assert sr.status_code==200 and any(x.get("memory_id")==mid or "tomatoes" in str(x).lower() for x in sr.json())

    # restart recovery: new client/app context, same DB
    client2=TestClient(app)
    sr2=client2.get(f"/users/{uid}/memories", params={"persona_id":pid}, headers=h)
    assert any(m["memory_id"]==mid for m in sr2.json())

    # simulate chroma loss and rebuild from sqlite
    index.clear()
    rb=client2.post(f"/api/memory/rebuild-index", headers=h)
    assert rb.status_code==200
    sr3=client2.get(f"/users/{uid}/memories", params={"q":"tomatoes","persona_id":pid}, headers=h)
    assert any((x.get("memory_id")==mid) or ("tomatoes" in str(x).lower()) for x in sr3.json())

    # isolation
    s2=client2.post("/auth/signup", json={"fullName":"Bob","email":"bob@test.dev","password":"pw123456"})
    h2={"Authorization":f"Bearer {s2.json()['access_token']}"}
    assert client2.get(f"/api/audio/{aid}", headers=h2).status_code==404
    assert client2.get(f"/memories/{mid}", headers=h2).status_code==404

    # delete memory, cannot retrieve
    d=client2.delete(f"/memories/{mid}", headers=h)
    assert d.status_code==200
    assert client2.get(f"/memories/{mid}", headers=h).status_code==404
    sr4=client2.get(f"/users/{uid}/memories", params={"q":"tomatoes","persona_id":pid}, headers=h)
    assert all(x.get("memory_id")!=mid for x in sr4.json())

    # failed operation doesn't lose data: force index failure on add
    monkeypatch.setattr(memory_service,"add",lambda *a,**k: (_ for _ in ()).throw(RuntimeError("index down")))
    mem2=client2.post(f"/personas/{pid}/memories/approve", headers=h, json={"items":[{"title":"Tea","persona_response":"Mom made tea","source_type":"note"}],"options":{}})
    assert mem2.status_code==200
    mid2=mem2.json()[0]["memory_id"]
    dbs=SessionLocal(); from app.models import EnhancedTextMemory as M; assert dbs.query(M).filter(M.memory_id==mid2).first() is not None; dbs.close()
