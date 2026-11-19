// Frontend API client — talks to the FastAPI backend in ../backend.
// Point EXPO_PUBLIC_API_URL at your backend, e.g. in frontend/.env:
//   EXPO_PUBLIC_API_URL=http://192.168.1.5:8000

import * as SecureStore from 'expo-secure-store';

export const API_BASE_URL = process.env.EXPO_PUBLIC_API_URL ?? 'http://localhost:8000';

const TOKEN_KEY = 'mendaly.token';
const USER_KEY = 'mendaly.user';

let unauthorizedHandler = null;
export const setUnauthorizedHandler = (fn) => {
    unauthorizedHandler = fn;
};

export const authStore = {
    saveSession: async (user, token) => {
        await SecureStore.setItemAsync(TOKEN_KEY, token);
        await SecureStore.setItemAsync(USER_KEY, JSON.stringify(user));
    },
    loadSession: async () => {
        const [token, raw] = await Promise.all([
            SecureStore.getItemAsync(TOKEN_KEY),
            SecureStore.getItemAsync(USER_KEY),
        ]);
        if (!token) return null;
        let user = null;
        try {
            user = raw ? JSON.parse(raw) : null;
        } catch {
            user = null;
        }
        return { token, user };
    },
    clearSession: async () => {
        await SecureStore.deleteItemAsync(TOKEN_KEY);
        await SecureStore.deleteItemAsync(USER_KEY);
    },
    getToken: () => SecureStore.getItemAsync(TOKEN_KEY),
};

export class ApiError extends Error {
    constructor(message, status) {
        super(message);
        this.status = status;
    }
}

async function authorizedHeaders(extra = {}) {
    const token = await SecureStore.getItemAsync(TOKEN_KEY);
    return {
        'Content-Type': 'application/json',
        ...(token ? { Authorization: `Bearer ${token}` } : {}),
        ...extra,
    };
}

async function request(path, options = {}) {
    const headers = await authorizedHeaders(options.headers ?? {});
    const res = await fetch(`${API_BASE_URL}${path}`, { ...options, headers });
    if (res.status === 401) {
        unauthorizedHandler?.();
        throw new ApiError('Your session expired. Please log in again.', 401);
    }
    if (!res.ok) {
        const body = await res.json().catch(() => ({}));
        throw new ApiError(body.detail ?? `Request failed (${res.status})`, res.status);
    }
    return res.json();
}

export const api = {
    signUp: ({ fullName, email, password }) =>
        request('/auth/signup', { method: 'POST', body: JSON.stringify({ fullName, email, password }) }),

    logIn: ({ email, password }) =>
        request('/auth/login', { method: 'POST', body: JSON.stringify({ email, password }) }),

    saveConsent: (userId, prefs) =>
        request(`/users/${userId}/consent`, { method: 'PUT', body: JSON.stringify(prefs) }),

    deleteAccount: (userId) =>
        request(`/users/${userId}`, { method: 'DELETE' }),

    listPersonas: (userId) =>
        request(`/users/${userId}/personas`),

    createPersona: (userId, draft, consent) =>
        request(`/users/${userId}/personas`, { method: 'POST', body: JSON.stringify({ draft, consent }) }),

    deletePersona: (personaId) =>
        request(`/personas/${personaId}`, { method: 'DELETE' }),

    setPersonaVoice: (personaId, enabled) =>
        request(`/personas/${personaId}/voice`, { method: 'POST', body: JSON.stringify({ enabled }) }),

    listMemories: (userId) =>
        request(`/users/${userId}/memories`),

    approveMemories: (personaId, items, options = {}) =>
        request(`/personas/${personaId}/memories/approve`, { method: 'POST', body: JSON.stringify({ items, options }) }),

    revokeMemory: (memoryId) =>
        request(`/memories/${memoryId}`, { method: 'DELETE' }),

    uploadMemory: async ({ personaId, sourceType, file }) => {
        const token = await SecureStore.getItemAsync(TOKEN_KEY);
        const form = new FormData();
        form.append('source_type', sourceType);
        if (file) {
            form.append('file', {
                uri: file.uri,
                name: file.name ?? 'upload',
                type: file.mimeType ?? file.type ?? 'application/octet-stream',
            });
        }
        const res = await fetch(`${API_BASE_URL}/personas/${personaId}/uploads`, {
            method: 'POST',
            headers: token ? { Authorization: `Bearer ${token}` } : {},
            body: form,
        });
        if (res.status === 401) {
            unauthorizedHandler?.();
            throw new ApiError('Your session expired. Please log in again.', 401);
        }
        if (!res.ok) {
            const body = await res.json().catch(() => ({}));
            const detail = body.detail ?? `Request failed (${res.status})`;
            if (res.status === 413) throw new ApiError(`File too large: ${detail}`, 413);
            if (res.status === 415) throw new ApiError(`Unsupported file type: ${detail}`, 415);
            throw new ApiError(detail, res.status);
        }
        return res.json();
    },

    getUploadStatus: (uploadId) =>
        request(`/uploads/${uploadId}/status`),

    pauseUpload: (uploadId) =>
        request(`/uploads/${uploadId}/pause`, { method: 'POST' }),

    getCandidates: (uploadId) =>
        request(`/uploads/${uploadId}/candidates`),

    listMessages: (personaId) =>
        request(`/personas/${personaId}/messages`),

    sendMessage: ({ personaId, text, voice }) =>
        request(`/personas/${personaId}/chat`, { method: 'POST', body: JSON.stringify({ text, voice: !!voice }) }),

    // Poll the audio endpoint for a generated voice reply.
    /** @returns {Promise<{ status: 'processing' } | { status: 'ready' } | { status: 'failed', error: string }>} */
    pollMessageAudio: async (personaId, messageId) => {
        const token = await SecureStore.getItemAsync(TOKEN_KEY);
        const res = await fetch(`${API_BASE_URL}/personas/${personaId}/messages/${messageId}/audio`, {
            headers: token ? { Authorization: `Bearer ${token}` } : {},
        });
        if (res.status === 401) {
            unauthorizedHandler?.();
            return { status: 'failed', error: 'Your session expired. Please log in again.' };
        }
        if (res.status === 202) return { status: 'processing' };
        if (res.status === 200) return { status: 'ready' };
        const body = await res.json().catch(() => ({}));
        return { status: 'failed', error: body.error ?? `Audio unavailable (${res.status})` };
    },

    messageAudioUrl: (personaId, messageId) =>
        `${API_BASE_URL}/personas/${personaId}/messages/${messageId}/audio`,

    exportData: (userId) =>
        request(`/users/${userId}/export`, { method: 'POST' }),

    updatePrivacy: (userId, prefs) =>
        request(`/users/${userId}/privacy`, { method: 'PUT', body: JSON.stringify(prefs) }),
};
