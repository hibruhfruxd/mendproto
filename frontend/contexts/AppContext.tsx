import React, { createContext, useContext, useEffect, useMemo, useState } from 'react';
import { api, clearToken, getToken, setToken, setUnauthorizedHandler } from '@/lib/api';
import { Memory, Persona, User, Consent, Message } from '@/services/types';

type VoiceState = { requested?: boolean; status?: string | null; audio_url?: string | null; error?: string | null; format?: string | null };
type SendChatResult = { reply: string; messageId?: string; voice?: VoiceState };
type Ctx = {
  user: User | null; booting: boolean; live: boolean; personas: Persona[]; memories: Memory[]; consent: Consent; error: string | null;
  signUp: (name: string, email: string, password: string) => Promise<void>;
  logIn: (email: string, password: string) => Promise<void>;
  signOut: () => Promise<void>;
  saveConsent: (c: Consent) => Promise<void>;
  createPersona: (draft: any) => Promise<any>;
  refresh: () => Promise<void>;
  sendChat: (personaId: string, text: string, voice?: boolean) => Promise<SendChatResult>;
  chatHistory: (personaId: string) => Promise<Message[]>;
  getPersonaVoice: (personaId: string) => Promise<any>;
  setPersonaVoice: (personaId: string, enabled: boolean) => Promise<any>;
  getMessageAudioStatus: (personaId: string, messageId: string) => Promise<any>;
  messageAudioUrl: (personaId: string, messageId: string) => string;
  uploadAndReview: (personaId: string, file: any, sourceType: string, onProgress: (p:number)=>void) => Promise<any[]>;
  approve: (personaId: string, items: any[]) => Promise<void>;
};
const App = createContext<Ctx | null>(null);
const defConsent: Consent = { storeMemories: true, voice: false, sharing: false, improve: false };

function mapPersona(x: any): Persona {
  return {
    id: x.persona_id || x.id,
    name: x.display_name || x.name || 'Persona',
    relationship: x.relationship_label || x.relationship || '',
    reason: x.description || '',
    tone: Array.isArray(x?.personality_configuration?.tone) ? x.personality_configuration.tone : (typeof x?.personality_configuration?.tone === 'string' && x.personality_configuration.tone ? x.personality_configuration.tone.split(',').map((s:string)=>s.trim()).filter(Boolean) : []),
    formality: Number(x?.personality_configuration?.formality ?? 30),
    humour: Number(x?.personality_configuration?.humour ?? 50),
    memoryDepth: Number(x?.personality_configuration?.memoryDepth ?? 50),
    phrases: Array.isArray(x?.personality_configuration?.phrases) ? x.personality_configuration.phrases.join(', ') : (x?.personality_configuration?.phrases || ''),
    avoidTopics: Array.isArray(x?.personality_configuration?.avoidTopics) ? x.personality_configuration.avoidTopics : [],
    noInventedFacts: x?.personality_configuration?.noInventedFacts ?? true,
    alwaysLabelAI: x?.personality_configuration?.alwaysLabelAI ?? true,
    timeLimit: x?.personality_configuration?.timeLimitMin ? `${x.personality_configuration.timeLimitMin} min per day` : '30 min per day',
    memories: 0, clips: 0, blockedTopics: Array.isArray(x?.personality_configuration?.avoidTopics) ? x.personality_configuration.avoidTopics.length : 0, complete: 100,
    lastChat: x.last_talked_at || undefined,
    isVoiceEnabled: !!x.is_voice_enabled,
    consentVerified: !!x.consent_verified,
  } as any;
}

function mapMessage(m: any): Message {
  return {
    id: m.id || m.message_id,
    from: (m.sender === 'user' || m.role === 'user') ? 'user' : 'ai',
    text: m.text || m.message_text || '',
    voice: m.voice ? { requested: !!m.voice.requested, status: m.voice.status ?? null, audio_url: m.voice.audio_url ?? null, format: m.voice.format ?? null } : undefined,
    createdAt: m.created_at,
  } as any;
}

export function AppProvider({ children }: { children: React.ReactNode }) {
  const [user, setUser] = useState<User | null>(null);
  const [booting, setBooting] = useState(true);
  const [live, setLive] = useState(false);
  const [personas, setPersonas] = useState<Persona[]>([]);
  const [memories, setMemories] = useState<Memory[]>([]);
  const [consent, setConsentState] = useState<Consent>(defConsent);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    setUnauthorizedHandler(() => { clearToken(); setUser(null); setLive(false); setPersonas([]); setMemories([]); });
    return () => setUnauthorizedHandler(null);
  }, []);

  const refresh = async (u: User | null = user, isLive: boolean = live) => {
    if (!u || !isLive) { setPersonas([]); setMemories([]); return; }
    const [p, m, c] = await Promise.all([api.listPersonas(u.id), api.listMemories(u.id), api.getConsent(u.id).catch(() => null)]);
    setPersonas(Array.isArray(p) ? p.map(mapPersona) : []);
    setMemories(Array.isArray(m) ? m.map((x: any) => ({ id: x.memory_id, title: x.title || 'Memory', subtitle: x.source_type || 'Memory', type: 'note', usedBy: [], approvedAt: x.approved_at })) : []);
    if (c) setConsentState({ storeMemories: !!c.storeMemories, voice: !!c.voice, sharing: !!(c.personaSharing ?? c.sharing), improve: !!c.improve });
  };

  useEffect(() => {
    (async () => {
      setBooting(true);
      try {
        const token = await getToken();
        if (!token) { setLive(false); setUser(null); return; }
        const me = await api.me();
        const u: User = { id: me.user_id, name: me.full_name || me.email || 'User', email: me.email, avatar: (me.full_name || me.email || 'u')[0].toLowerCase() };
        setUser(u); setLive(true);
        await refresh(u, true);
      } catch (e: any) {
        await clearToken();
        setUser(null); setLive(false);
        setError(e?.message || null);
      } finally {
        setBooting(false);
      }
    })();
  }, []);

  const signUp = async (name: string, email: string, password: string) => {
    setError(null);
    const r = await api.signUp(name, email, password);
    await setToken(r.access_token);
    const u: User = { id: r.user_id, name: r.full_name || name, email: r.email, avatar: (name||'a')[0].toLowerCase() };
    setUser(u); setLive(true);
    await refresh(u, true);
  };
  const logIn = async (email: string, password: string) => {
    setError(null);
    const r = await api.logIn(email, password);
    await setToken(r.access_token);
    const u: User = { id: r.user_id, name: r.full_name || 'User', email: r.email, avatar: (r.full_name || r.email || 'u')[0].toLowerCase() };
    setUser(u); setLive(true);
    await refresh(u, true);
  };
  const signOut = async () => { await clearToken(); setUser(null); setLive(false); setPersonas([]); setMemories([]); setConsentState(defConsent); };
  const saveConsent = async (c: Consent) => {
    setConsentState(c);
    if (!user || !live) throw new Error('Not authenticated');
    await api.saveConsent(user.id, c);
  };
  const createPersona = async (draft: any) => {
    if (!user || !live) throw new Error('Not authenticated');
    const payload = {
      name: draft.name,
      relationship: draft.relationship,
      reason: draft.reason,
      tone: Array.isArray(draft.tone) ? draft.tone : draft.tone,
      formality: draft.formality,
      humour: draft.humour,
      memoryDepth: draft.memoryDepth,
      phrases: draft.phrases,
      avoidTopics: draft.avoidTopics || [],
      noInventedFacts: draft.noInventedFacts,
      alwaysLabelAI: draft.alwaysLabelAI,
      timeLimit: draft.timeLimit,
      timeLimitMin: draft.timeLimitMin,
    };
    const created = await api.createPersona(user.id, payload, { owns_data_rights: true, acknowledges_ai_not_real_person: true });
    await refresh(user, live);
    return created;
  };
  const sendChat = async (personaId: string, text: string, voice = false): Promise<SendChatResult> => {
    if (!user || !live) throw new Error('Not authenticated');
    const r = await api.sendMessage(personaId, text, voice);
    return { reply: r.reply || '', messageId: r.message_id, voice: r.voice || undefined };
  };
  const chatHistory = async (personaId: string): Promise<Message[]> => {
    if (!user || !live) throw new Error('Not authenticated');
    const rows = await api.listMessages(personaId);
    return Array.isArray(rows) ? rows.map(mapMessage) : [];
  };
  const getPersonaVoice = async (personaId: string) => { if (!user || !live) throw new Error('Not authenticated'); return api.getPersonaVoice(personaId); };
  const setPersonaVoice = async (personaId: string, enabled: boolean) => { if (!user || !live) throw new Error('Not authenticated'); const r = await api.setPersonaVoice(personaId, enabled); await refresh(user, live); return r; };
  const getMessageAudioStatus = async (personaId: string, messageId: string) => api.getMessageAudioStatus(personaId, messageId);
  const messageAudioUrl = (personaId: string, messageId: string) => api.messageAudioUrl(personaId, messageId);

  const uploadAndReview = async (personaId: string, file: any, sourceType: string, onProgress: (p:number)=>void) => {
    if (!user || !live) throw new Error('Not authenticated');
    if (sourceType === 'audio') {
      onProgress(10);
      const up = await api.uploadAudio(personaId || null, file, true, null);
      const audioId = up.id;
      for (let i = 0; i < 120; i++) {
        const st = await api.getAudio(audioId);
        const sstatus = st.transcription_status || 'uploaded';
        if (sstatus === 'queued' || sstatus === 'uploaded') onProgress(35 + Math.min(20, i));
        else if (sstatus === 'processing') onProgress(55 + Math.min(25, i / 2));
        else if (sstatus === 'completed' || sstatus === 'empty' || sstatus === 'failed' || sstatus === 'skipped') { onProgress(95); break; }
        await new Promise(r => setTimeout(r, 1000));
      }
      const final = await api.getAudio(audioId);
      const transcript = final.transcript || '';
      const status = final.transcription_status || 'unknown';
      return [{ __audioId: audioId, __transcript: transcript, __status: status, __error: final.transcription_error || null, title: file?.name || 'Audio note', subtitle: `Audio • ${status}`, persona_response: transcript || '(no transcript)', source_type: 'audio_transcript', memory_id: null }];
    }
    const up = await api.uploadMemory(personaId, sourceType, file);
    for (let i = 0; i < 30; i++) { const st = await api.uploadStatus(up.upload_id); onProgress(st.status === 'done' ? 72 : Math.min(70, i * 4)); if (st.status === 'done' || st.status === 'failed') break; await new Promise(r => setTimeout(r, 500)); }
    return await api.candidates(up.upload_id);
  };
  const approve = async (personaId: string, items: any[]) => {
    if (!user || !live) throw new Error('Not authenticated');
    const payload = items.map((it: any) => ({ memory_id: it.memory_id || undefined, title: it.title, persona_response: it.persona_response || it.__transcript || '', source_type: it.source_type || 'audio_transcript' }));
    await api.approveMemories(personaId, payload, {});
    await refresh(user, live);
  };

  const value = useMemo(() => ({ user, booting, live, personas, memories, consent, error, signUp, logIn, signOut, saveConsent, createPersona, refresh: () => refresh(), sendChat, chatHistory, getPersonaVoice, setPersonaVoice, getMessageAudioStatus, messageAudioUrl, uploadAndReview, approve }), [user, booting, live, personas, memories, consent, error]);
  return <App.Provider value={value}>{children}</App.Provider>;
}
export const useApp = () => { const v = useContext(App); if (!v) throw new Error('AppProvider missing'); return v; };
