import * as SecureStore from 'expo-secure-store';

export const API_BASE_URL = process.env.EXPO_PUBLIC_API_URL ?? 'http://localhost:8000';
const TOKEN_KEY = 'mendly.token';
let onUnauthorized: (() => void) | null = null;
export const setUnauthorizedHandler = (fn: (() => void) | null) => { onUnauthorized = fn; };

export async function getToken() { try { return await SecureStore.getItemAsync(TOKEN_KEY); } catch { return null; } }
export async function setToken(token: string) { try { await SecureStore.setItemAsync(TOKEN_KEY, token); } catch {} }
export async function clearToken() { try { await SecureStore.deleteItemAsync(TOKEN_KEY); } catch {} }

async function req(path: string, init: RequestInit = {}) {
  const token = await getToken();
  const headers: any = { ...(init.headers || {}) };
  if (!(init.body instanceof FormData)) headers['Content-Type'] = headers['Content-Type'] || 'application/json';
  if (token) headers.Authorization = `Bearer ${token}`;
  const res = await fetch(`${API_BASE_URL}${path}`, { ...init, headers });
  if (res.status === 401) onUnauthorized?.();
  const text = await res.text();
  let data: any = null; try { data = text ? JSON.parse(text) : null; } catch { data = text; }
  if (!res.ok) throw Object.assign(new Error(data?.detail || `Request failed (${res.status})`), { status: res.status, data });
  return data;
}

export const api = {
  signUp: (fullName: string, email: string, password: string) => req('/auth/signup', { method: 'POST', body: JSON.stringify({ fullName, email, password }) }),
  logIn: (email: string, password: string) => req('/auth/login', { method: 'POST', body: JSON.stringify({ email, password }) }),
  me: () => req('/users/me'),
  getConsent: (userId: string) => req(`/users/${userId}/consent`),
  saveConsent: (userId: string, prefs: any) => req(`/users/${userId}/consent`, { method: 'PUT', body: JSON.stringify({
    storeMemories: !!prefs.storeMemories,
    voice: !!prefs.voice,
    personaSharing: !!(prefs.personaSharing ?? prefs.sharing),
    sharing: !!(prefs.personaSharing ?? prefs.sharing),
    improve: !!prefs.improve,
  }) }),
  listPersonas: (userId: string) => req(`/users/${userId}/personas`),
  createPersona: (userId: string, draft: any, consent: any) => req(`/users/${userId}/personas`, { method: 'POST', body: JSON.stringify({ draft, consent }) }),
  deletePersona: (personaId: string) => req(`/personas/${personaId}`, { method: 'DELETE' }),
  listMemories: (userId: string) => req(`/users/${userId}/memories`),
  approveMemories: (personaId: string, items: any[], options: any = {}) => req(`/personas/${personaId}/memories/approve`, { method: 'POST', body: JSON.stringify({ items, options }) }),
  revokeMemory: (memoryId: string) => req(`/memories/${memoryId}`, { method: 'DELETE' }),
  uploadMemory: async (personaId: string, sourceType: string, file: any) => {
    const form = new FormData();
    form.append('source_type', sourceType);
    if (file) form.append('file', { uri: file.uri, name: file.name || 'upload', type: file.mimeType || 'application/octet-stream' } as any);
    return req(`/personas/${personaId}/uploads`, { method: 'POST', body: form });
  },
  uploadStatus: (uploadId: string) => req(`/uploads/${uploadId}/status`),
  candidates: (uploadId: string) => req(`/uploads/${uploadId}/candidates`),
  listMessages: (personaId: string) => req(`/personas/${personaId}/messages`),
  sendMessage: (personaId: string, text: string, voice = false) => req(`/personas/${personaId}/chat`, { method: 'POST', body: JSON.stringify({ text, voice }) }),
  getPersonaVoice: (personaId: string) => req(`/personas/${personaId}/voice`),
  setPersonaVoice: (personaId: string, enabled: boolean) => req(`/personas/${personaId}/voice`, { method: 'POST', body: JSON.stringify({ enabled }) }),
  getMessageAudioStatus: (personaId: string, messageId: string) => req(`/personas/${personaId}/messages/${messageId}/audio/status`),
  messageAudioUrl: (personaId: string, messageId: string) => `${API_BASE_URL}/personas/${personaId}/messages/${messageId}/audio`,
  exportData: (userId: string) => req(`/users/${userId}/export`, { method: 'POST' }),
  deleteAccount: (userId: string) => req(`/users/${userId}`, { method: 'DELETE' }),
  updatePrivacy: (userId: string, prefs: any) => req(`/users/${userId}/privacy`, { method: 'PUT', body: JSON.stringify(prefs) }),
  uploadAudio: async (personaId: string | null, file: { uri: string; name?: string; mimeType?: string }, transcribe = true, conversationId?: string | null) => {
    const form = new FormData();
    if (personaId) form.append('persona_id', personaId);
    if (conversationId) form.append('conversation_id', conversationId);
    form.append('transcribe', String(transcribe));
    form.append('file', { uri: file.uri, name: file.name || 'audio.m4a', type: file.mimeType || 'audio/m4a' } as any);
    return req('/api/audio/upload', { method: 'POST', body: form });
  },
  getAudio: (audioId: string) => req(`/api/audio/${audioId}`),
  getAudioTranscript: (audioId: string) => req(`/api/audio/${audioId}/transcript`),
  transcribeAudio: (audioId: string, force = true) => req(`/api/audio/${audioId}/transcribe${force ? '?force=true' : ''}`, { method: 'POST' }),
  listAudio: (personaId?: string) => req(`/api/audio/${personaId ? `?persona_id=${encodeURIComponent(personaId)}` : ''}`),
};
