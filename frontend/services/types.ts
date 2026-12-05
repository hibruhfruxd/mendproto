export type User = { id: string; name: string; email: string; avatar: string };
export type Consent = { storeMemories: boolean; voice: boolean; sharing: boolean; personaSharing?: boolean; improve: boolean };
export type ConsentLog = { id: string; at: string; key: keyof Consent | 'memory' | 'persona'; value: boolean; label: string };
export type Memory = { id: string; title: string; subtitle: string; type: 'photo' | 'voice' | 'note' | 'chat' | 'doc'; usedBy: string[]; approvedAt?: string; private?: boolean; details?: string };
export type ReviewItem = { id: string; icon: string; title: string; subtitle: string; on: boolean };
export type Persona = { id: string; name: string; relationship: string; reason: string; tone: string[]; formality: number; humour: number; memoryDepth: number; phrases: string; avoidTopics: string[]; noInventedFacts: boolean; alwaysLabelAI: boolean; timeLimit: string; memories: number; clips: number; blockedTopics: number; complete: number; lastChat?: string; isVoiceEnabled?: boolean; consentVerified?: boolean };
export type VoiceMeta = { requested?: boolean; status?: string | null; audio_url?: string | null; error?: string | null; format?: string | null };
export type Message = { id: string; from: 'ai' | 'user'; text: string; source?: string; voice?: VoiceMeta; createdAt?: string };
