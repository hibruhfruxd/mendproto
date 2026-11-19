// Frontend API client — talks to the FastAPI backend in ../backend.
// Set EXPO_PUBLIC_API_URL to point at a different backend, e.g. in frontend/.env:
//   EXPO_PUBLIC_API_URL=http://192.168.1.5:8000

export const API_BASE_URL = process.env.EXPO_PUBLIC_API_URL ?? 'http://localhost:8000';

async function request(path, options = {}) {
    const res = await fetch(`${API_BASE_URL}${path}`, {
        headers: { 'Content-Type': 'application/json' },
        ...options,
    });
    if (!res.ok) {
        const body = await res.json().catch(() => ({}));
        throw new Error(body.detail ?? `Request failed (${res.status})`);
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

    listMemories: (userId) =>
        request(`/users/${userId}/memories`),

    approveMemories: (personaId, items, options = {}) =>
        request(`/personas/${personaId}/memories/approve`, { method: 'POST', body: JSON.stringify({ items, options }) }),

    revokeMemory: (memoryId) =>
        request(`/memories/${memoryId}`, { method: 'DELETE' }),

    uploadMemory: async ({ personaId, sourceType, file }) => {
        const form = new FormData();
        form.append('source_type', sourceType);
        if (file) {
            form.append('file', {
                uri: file.uri,
                name: file.name ?? 'upload',
                type: file.mimeType ?? file.type ?? 'application/octet-stream',
            });
        }
        const res = await fetch(`${API_BASE_URL}/personas/${personaId}/uploads`, { method: 'POST', body: form });
        if (!res.ok) {
            const body = await res.json().catch(() => ({}));
            throw new Error(body.detail ?? `Request failed (${res.status})`);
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

    sendMessage: ({ personaId, text }) =>
        request(`/personas/${personaId}/chat`, { method: 'POST', body: JSON.stringify({ text }) }),

    exportData: (userId) =>
        request(`/users/${userId}/export`, { method: 'POST' }),

    updatePrivacy: (userId, prefs) =>
        request(`/users/${userId}/privacy`, { method: 'PUT', body: JSON.stringify(prefs) }),
};
