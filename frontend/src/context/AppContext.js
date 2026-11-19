import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { api, authStore, setUnauthorizedHandler } from '../api';

const AppCtx = createContext(null);
const tempId = () => `tmp_${Date.now()}_${Math.random().toString(36).slice(2, 7)}`;
const now = () => new Date().toISOString();

export const emptyDraft = {
    name: '',
    relationship: '',
    reason: '',
    tone: 'Warm',
    formality: 30,
    humour: 70,
    memoryDepth: 55,
    phrases: '',
    avoidTopics: [],
    timeLimitMin: 30, // 0 = unlimited
};

export function AppProvider({ children }) {
    const [user, setUser] = useState(null);
    const [consentDone, setConsentDone] = useState(false);
    const [personas, setPersonas] = useState([]);
    const [memories, setMemories] = useState([]);
    const [chats, setChats] = useState({}); // { [personaId]: message[] }
    const [draft, setDraft] = useState(emptyDraft);
    const [booting, setBooting] = useState(true);

    const loadUserData = useCallback(async (u) => {
        const [p, m] = await Promise.all([api.listPersonas(u.user_id), api.listMemories(u.user_id)]);
        setPersonas(p);
        setMemories(m);
    }, []);

    const resetSession = useCallback(() => {
        authStore.clearSession().catch(() => {});
        setUser(null);
        setConsentDone(false);
        setPersonas([]);
        setMemories([]);
        setChats({});
        setDraft(emptyDraft);
    }, []);

    // A 401 anywhere in the API layer forces the app back to login.
    useEffect(() => {
        setUnauthorizedHandler(() => resetSession);
        return () => setUnauthorizedHandler(null);
    }, [resetSession]);

    // Restore a persisted session on boot.
    useEffect(() => {
        (async () => {
            try {
                const session = await authStore.loadSession();
                if (session?.token && session?.user) {
                    // Validate the token with a cheap authenticated call.
                    await api.listPersonas(session.user.user_id);
                    await loadUserData(session.user);
                    setConsentDone(true);
                    setUser(session.user);
                }
            } catch {
                await authStore.clearSession();
            } finally {
                setBooting(false);
            }
        })();
    }, [loadUserData]);

    const signUp = async (fullName, email, password) => {
        const u = await api.signUp({ fullName, email, password });
        await authStore.saveSession(
            { user_id: u.user_id, email: u.email, full_name: u.full_name },
            u.access_token
        );
        await loadUserData(u);
        setConsentDone(false);
        setUser(u);
    };

    const logIn = async (email, password) => {
        const u = await api.logIn({ email, password });
        await authStore.saveSession(
            { user_id: u.user_id, email: u.email, full_name: u.full_name },
            u.access_token
        );
        await loadUserData(u);
        setConsentDone(true);
        setUser(u);
    };

    const signOut = () => {
        resetSession();
    };

    const saveConsent = async (prefs) => {
        await api.saveConsent(user.user_id, prefs);
        setConsentDone(true);
    };

    const deleteAccount = async () => {
        await api.deleteAccount(user.user_id);
        resetSession();
    };

    const updateDraft = (patch) => setDraft((d) => ({ ...d, ...patch }));
    const resetDraft = () => setDraft(emptyDraft);

    const createPersona = async (consent) => {
        const p = await api.createPersona(user.user_id, draft, consent);
        setPersonas((prev) => [p, ...prev]);
        resetDraft();
        return p;
    };

    const setPersonaVoice = async (personaId, enabled) => {
        const updated = await api.setPersonaVoice(personaId, enabled);
        setPersonas((prev) => prev.map((p) => (p.persona_id === personaId ? { ...p, ...updated } : p)));
        return updated;
    };

    const deletePersona = async (personaId) => {
        await api.deletePersona(personaId);
        setPersonas((p) => p.filter((x) => x.persona_id !== personaId));
        setMemories((m) => m.filter((x) => x.persona_id !== personaId));
        setChats((c) => {
            const next = { ...c };
            delete next[personaId];
            return next;
        });
    };

    const approveMemories = async (personaId, items, options) => {
        const saved = await api.approveMemories(personaId, items, options);
        setMemories((prev) => [...saved, ...prev]);
        return saved;
    };

    const revokeMemory = async (memoryId) => {
        await api.revokeMemory(memoryId);
        setMemories((m) => m.filter((x) => x.memory_id !== memoryId));
    };

    const loadChat = useCallback(async (personaId) => {
        const msgs = await api.listMessages(personaId);
        setChats((c) => ({ ...c, [personaId]: msgs }));
    }, []);

    const sendChat = async (personaId, text, voice = false) => {
        const mine = { id: tempId(), sender: 'user', text, created_at: now() };
        setChats((c) => ({ ...c, [personaId]: [...(c[personaId] || []), mine] }));

        const { reply, voice: voiceInfo } = await api.sendMessage({ personaId, text, voice });
        const theirs = reply
            ? { id: tempId(), sender: 'persona_ai', text: reply, created_at: now(), voice: voiceInfo ?? null }
            : null;
        if (theirs) {
            setChats((c) => ({ ...c, [personaId]: [...(c[personaId] || []), theirs] }));
        }
        return { reply, voice: voiceInfo ?? null };
    };

    return (
        <AppCtx.Provider
            value={{
                user, consentDone, personas, memories, chats, draft, booting,
                signUp, logIn, signOut, saveConsent, deleteAccount,
                updateDraft, resetDraft, createPersona, deletePersona, setPersonaVoice,
                approveMemories, revokeMemory, loadChat, sendChat,
            }}
        >
            {children}
        </AppCtx.Provider>
    );
}

export const useApp = () => useContext(AppCtx);
