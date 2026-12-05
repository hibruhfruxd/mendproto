from datetime import datetime, timezone

def iso(dt):
    if dt is None: return None
    if dt.tzinfo is None: dt = dt.replace(tzinfo=timezone.utc)
    return dt.isoformat().replace("+00:00", "Z")

def user_out(u):
    return {"user_id":u.user_id, "username":getattr(u,'username',None), "email":u.email, "full_name":u.full_name, "ethics_policy_accepted":u.ethics_policy_accepted, "created_at":iso(u.created_at), "updated_at":iso(getattr(u,'updated_at',None))}

def persona_out(p):
    return {"persona_id":p.persona_id, "user_id":p.user_id, "display_name":p.display_name, "relationship_label":p.relationship_label, "description":getattr(p,'description',None), "avatar_initial":p.avatar_initial, "avatar_path":getattr(p,'avatar_path',None), "is_voice_enabled":p.is_voice_enabled, "consent_verified":p.consent_verified, "last_talked_at":iso(p.last_talked_at), "created_at":iso(p.created_at), "updated_at":iso(getattr(p,'updated_at',None))}

def memory_out(m):
    return {"memory_id":m.memory_id, "user_id":getattr(m,'user_id',None), "persona_id":m.persona_id, "conversation_id":getattr(m,'conversation_id',None), "source_type":m.source_type, "memory_type":getattr(m,'memory_type',None), "title":getattr(m,'title',None) or m.context_prompt, "content":getattr(m,'content',None) or m.persona_response, "persona_response":m.persona_response, "importance":getattr(m,'importance',None), "metadata":getattr(m,'metadata_json',None) or {}, "created_at":iso(getattr(m,'created_at',None) or m.original_timestamp), "updated_at":iso(getattr(m,'updated_at',None)), "approved_at":iso(m.approved_at)}

def message_out(m):
    audio_key = getattr(m, "voice_audio_key", None)
    persona_id = m.persona_id
    return {"id":m.message_id, "conversation_id":getattr(m,'conversation_id',None), "persona_id":persona_id, "sender":m.sender, "role":getattr(m,'role',None) or ("user" if m.sender=="user" else "assistant"), "text":m.message_text, "audio_path":getattr(m,'audio_path',None), "created_at":iso(m.created_at), "metadata":getattr(m,'metadata_json',None) or {}, "voice":{"requested":bool(getattr(m,'voice_requested',False)), "status":getattr(m,'voice_status',None), "audio_url":f"/personas/{persona_id}/messages/{m.message_id}/audio" if audio_key else None}}
