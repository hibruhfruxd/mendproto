import { Consent, ConsentLog, Memory, Persona, User, Message, ReviewItem } from './types';

let consent: Consent = { storeMemories: true, voice: false, sharing: false, improve: false };
let logs: ConsentLog[] = [];
let user: User = { id: '', name: '', email: '', avatar: '' };
let memories: Memory[] = [];
let personas: Persona[] = [];
let reviewItems: ReviewItem[] = [];

const delay = (ms = 250) => new Promise(r => setTimeout(r, ms));
const id = () => Math.random().toString(36).slice(2, 9);

export const AuthService = {
  async signUp() { await delay(); return { ok: true }; },
  async verifyOtp(_code: string) { await delay(); return { ok: true }; },
  async logIn() { await delay(); return user; },
  async faceId() { await delay(); return user; },
  async me() { return user; },
};

export const ConsentService = {
  async get() { return { ...consent }; },
  async set(next: Partial<Consent>) {
    consent = { ...consent, ...next };
    Object.entries(next).forEach(([k, v]) => {
      logs.unshift({ id: id(), at: new Date().toDateString(), key: k as any, value: !!v, label: `${k} ${v ? 'enabled' : 'disabled'}` });
    });
    return { ...consent };
  },
  async history() { return [...logs]; },
};

export const MemoryService = {
  async list() { await delay(50); return [...memories]; },
  async get(memoryId: string) { return memories.find(m => m.id === memoryId) || null; },
  async processUpload(onProgress: (p: number) => void) {
    let p = 0;
    return await new Promise<{ ok: true }>((resolve) => {
      const t = setInterval(() => {
        p += 4;
        onProgress(Math.min(72, p));
        if (p >= 72) { clearInterval(t); resolve({ ok: true }); }
      }, 120);
    });
  },
  async reviewItems() { return reviewItems.map(r => ({ ...r })); },
  async saveReview(items: ReviewItem[]) { reviewItems = items; return { ok: true }; },
  async delete(memoryId: string) { memories = memories.filter(m => m.id !== memoryId); return { ok: true }; },
};

export const PersonaService = {
  async list() { await delay(50); return [...personas]; },
  async create(p: Partial<Persona>) {
    const np: Persona = {
      id: id(),
      name: `${p.name || 'Persona'} (AI)`,
      relationship: p.relationship || 'Friend',
      reason: p.reason || '',
      tone: p.tone || [],
      formality: p.formality ?? 30,
      humour: p.humour ?? 50,
      memoryDepth: p.memoryDepth ?? 50,
      phrases: p.phrases || '',
      avoidTopics: p.avoidTopics || [],
      noInventedFacts: p.noInventedFacts ?? true,
      alwaysLabelAI: true,
      timeLimit: p.timeLimit || '30 min per day',
      memories: 0,
      clips: 0,
      blockedTopics: (p.avoidTopics || []).length,
      complete: 100,
    };
    personas = [np, ...personas];
    return np;
  },
};

export const ChatService = {
  async history(_personaId: string): Promise<Message[]> {
    return [];
  },
  async send(_personaId: string, text: string): Promise<Message> {
    await delay(300);
    return { id: id(), from: 'ai', text: '' };
  },
};
