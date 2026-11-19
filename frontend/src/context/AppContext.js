import React, { createContext, useCallback, useContext, useEffect, useState } from 'react';
import { api } from '../api';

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

    const loadUserData = useCallback(async (u) => {
        const [p, m] = await Promise.all([api.listPersonas(u.user_id), api.listMemories(u.user_id)]);
        setPersonas(p);
        setMemories(m);
    }, []);

    // No OTP: signing up or logging in goes straight into the app
    const signUp = async (fullName, email, password) => {
        const u = await api.signUp({ fullName, email, password });
        await loadUserData(u);
        setConsentDone(false);
        setUser(u);
    };

    const logIn = async (email, password) => {
        const u = await api.logIn({ email, password });
        await loadUserData(u);
        setConsentDone(true);
        setUser(u);
    };

    // App opens without login for now. Try the backend test account when it is
    // reachable; otherwise fall back to a local guest session so the app opens anyway.
    const enterGuestMode = useCallback(() => {
        setPersonas([]);
        setMemories([]);
        setConsentDone(true);
        setUser({ user_id: 'guest', email: 'guest@mendaly.local', full_name: 'Guest' });
    }, []);

    useEffect(() => {
        if (process.env.EXPO_PUBLIC_AUTO_LOGIN === '0') return;
        logIn('test@mendaly.dev', 'test123').catch(enterGuestMode);
        // eslint-disable-next-line react-hooks/exhaustive-deps
    }, [enterGuestMode]);

    const signOut = () => {
        setUser(null);
        setConsentDone(false);
        setPersonas([]);
        setMemories([]);
        setChats({});
        setDraft(emptyDraft);
    };

    const saveConsent = async (prefs) => {
        await api.saveConsent(user.user_id, prefs);
        setConsentDone(true);
    };

    const deleteAccount = async () => {
        await api.deleteAccount(user.user_id);
        signOut();
    };

    const updateDraft = (patch) => setDraft((d) => ({ ...d, ...patch }));
    const resetDraft = () => setDraft(emptyDraft);

    const createPersona = async (consent) => {
        const p = await api.createPersona(user.user_id, draft, consent);
        setPersonas((prev) => [p, ...prev]);
        resetDraft();
        return p;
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

    const sendChat = async (personaId, text) => {
        const mine = { id: tempId(), sender: 'user', text, created_at: now() };
        setChats((c) => ({ ...c, [personaId]: [...(c[personaId] || []), mine] }));

        const { reply } = await api.sendMessage({ personaId, text });
        if (reply) {
            const theirs = { id: tempId(), sender: 'persona_ai', text: reply, created_at: now() };
            setChats((c) => ({ ...c, [personaId]: [...(c[personaId] || []), theirs] }));
        }
        return reply;
    };

    return (
        <AppCtx.Provider
            value={{
                user, consentDone, personas, memories, chats, draft,
                signUp, logIn, signOut, saveConsent, deleteAccount,
                updateDraft, resetDraft, createPersona, deletePersona,
                approveMemories, revokeMemory, loadChat, sendChat,
            }}
        >
            {children}
        </AppCtx.Provider>
    );
}

export const useApp = () => useContext(AppCtx);