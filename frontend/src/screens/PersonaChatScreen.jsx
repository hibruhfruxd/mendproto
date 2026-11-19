import React, { useEffect, useMemo, useState } from 'react';
import { View, Text, FlatList, Pressable, Alert, KeyboardAvoidingView, Platform, TextInput, StyleSheet, ActivityIndicator } from 'react-native';
import { useAudioPlayer } from 'expo-audio';
import * as SecureStore from 'expo-secure-store';
import { useApp } from '../context/AppContext';
import { useTheme } from '../context/ThemeContext';
import { Header, Caption, Empty } from '../components/ui';
import { api, API_BASE_URL } from '../api';
import { R } from '../theme';

const TOKEN_KEY = 'mendaly.token';

function PlayButton({ uri, token }) {
    const { colors } = useTheme();
    const styles = useMemo(() => makeStyles(colors), [colors]);
    const player = useAudioPlayer({ uri, headers: { Authorization: `Bearer ${token}` } });
    return (
        <Pressable onPress={() => player.play()} style={styles.voiceRow} accessibilityRole="button">
            <Text style={{ color: colors.primary, fontWeight: '700' }}>Play voice reply</Text>
        </Pressable>
    );
}

function VoiceBubble({ personaId, messageId, token }) {
    const { colors } = useTheme();
    const styles = useMemo(() => makeStyles(colors), [colors]);
    const [state, setState] = useState(
        /** @type {{ status: 'processing' | 'ready' | 'failed', error: string | null }} */ ({ status: 'processing', error: null })
    );

    useEffect(() => {
        let alive = true;
        const started = Date.now();
        const t = setInterval(async () => {
            try {
                const res = await api.pollMessageAudio(personaId, messageId);
                if (!alive) return;
                if (res.status === 'ready') {
                    setState({ status: 'ready', error: null });
                    clearInterval(t);
                } else if (res.status === 'failed') {
                    setState({ status: 'failed', error: res.error });
                    clearInterval(t);
                } else if (Date.now() - started > 120000) {
                    setState({ status: 'failed', error: 'Timed out waiting for voice synthesis.' });
                    clearInterval(t);
                }
            } catch {
                // transient network error — keep polling until the timeout above
            }
        }, 1500);
        return () => {
            alive = false;
            clearInterval(t);
        };
    }, [personaId, messageId]);

    if (state.status === 'processing') {
        return (
            <View style={styles.voiceRow}>
                <ActivityIndicator color={colors.textMuted} size="small" />
                <Caption style={{ marginLeft: 6 }}>Preparing voice…</Caption>
            </View>
        );
    }
    if (state.status === 'failed') {
        return <Caption style={{ color: colors.danger, marginTop: 6 }}>Voice reply failed: {state.error}</Caption>;
    }
    return <PlayButton uri={`${API_BASE_URL}/personas/${personaId}/messages/${messageId}/audio`} token={token} />;
}

export function PersonaChatScreen({ route, navigation }) {
    const { personaId } = route.params;
    const { personas, chats, loadChat, sendChat } = useApp();
    const { colors } = useTheme();
    const styles = useMemo(() => makeStyles(colors), [colors]);

    const [text, setText] = useState('');
    const [sending, setSending] = useState(false);
    const [voiceOn, setVoiceOn] = useState(false);
    const [token, setToken] = useState(null);

    const persona = personas.find((p) => p.persona_id === personaId);
    const voiceEnabled = !!persona?.is_voice_enabled;
    const messages = chats[personaId] || [];

    useEffect(() => {
        SecureStore.getItemAsync(TOKEN_KEY).then(setToken);
    }, []);

    useEffect(() => {
        loadChat(personaId).catch((e) => Alert.alert('Could not load chat', e.message));
    }, [personaId, loadChat]);

    const send = async () => {
        const t = text.trim();
        if (!t || sending) return;
        setText('');
        setSending(true);
        try {
            await sendChat(personaId, t, voiceEnabled && voiceOn);
        } catch (e) {
            Alert.alert('Message not sent', e.message);
        } finally {
            setSending(false);
        }
    };

    const toggleVoice = async () => {
        if (!voiceEnabled) {
            Alert.alert(
                'Enable voice first',
                'This persona does not have voice enabled yet.',
                [
                    { text: 'Cancel', style: 'cancel' },
                    { text: 'Enable voice', onPress: () => navigation.navigate('VoiceConsent', { personaId }) },
                ]
            );
            return;
        }
        setVoiceOn((v) => !v);
    };

    const canSend = !!text.trim() && !sending;

    return (
        <KeyboardAvoidingView style={styles.root} behavior={Platform.OS === 'ios' ? 'padding' : undefined}>
            <Header
                title={persona ? `${persona.display_name} (AI)` : 'Persona'}
                onBack={navigation.goBack}
            />
            <View style={styles.subtitleRow}>
                <Caption style={{ textAlign: 'center' }}>AI persona · always labelled as AI</Caption>
                <Pressable
                    onPress={toggleVoice}
                    accessibilityRole="button"
                    style={[styles.voiceToggle, voiceEnabled && voiceOn && { backgroundColor: colors.primary + '26', borderColor: colors.primary }]}
                >
                    <Text style={{ color: voiceEnabled ? (voiceOn ? colors.primary : colors.text) : colors.textMuted, fontWeight: '600', fontSize: 12 }}>
                        {voiceEnabled ? (voiceOn ? 'Voice on' : 'Voice off') : 'Enable voice'}
                    </Text>
                </Pressable>
            </View>

            <FlatList
                data={messages}
                keyExtractor={(m) => String(m.id)}
                contentContainerStyle={styles.list}
                ListEmptyComponent={<Empty text="No messages yet. Say something to start the conversation." />}
                renderItem={({ item }) => {
                    const mine = item.sender === 'user';
                    const voice = !mine && item.voice ? item.voice : null;
                    const messageId = voice?.audio_url?.split('/').slice(-2)[0];
                    return (
                        <View style={[styles.bubble, mine ? styles.mine : styles.theirs]}>
                            <Text style={mine ? styles.mineText : styles.theirsText}>{item.text}</Text>
                            {voice && voice.status === 'processing' && token && personaId && (
                                <VoiceBubble
                                    personaId={personaId}
                                    messageId={messageId}
                                    token={token}
                                />
                            )}
                            {voice && voice.status === 'unavailable' && (
                                <Caption style={{ color: colors.textMuted, marginTop: 6 }}>
                                    Voice unavailable{voice.reason ? ` (${voice.reason})` : ''}.
                                </Caption>
                            )}
                        </View>
                    );
                }}
            />

            <View style={styles.inputBar}>
                <TextInput
                    value={text}
                    onChangeText={setText}
                    placeholder="Say something..."
                    placeholderTextColor={colors.textMuted}
                    onSubmitEditing={send}
                    returnKeyType="send"
                    style={styles.input}
                />
                <Pressable
                    onPress={send}
                    disabled={!canSend}
                    style={[styles.sendBtn, { opacity: canSend ? 1 : 0.4 }]}
                >
                    <Text style={styles.sendText}>Send</Text>
                </Pressable>
            </View>
        </KeyboardAvoidingView>
    );
}

const makeStyles = (c) =>
    StyleSheet.create({
        root: { flex: 1, backgroundColor: c.background },
        subtitleRow: { alignItems: 'center', marginBottom: 8 },
        voiceToggle: {
            marginTop: 6,
            borderWidth: 1,
            borderColor: c.border,
            borderRadius: 999,
            paddingHorizontal: 14,
            paddingVertical: 6,
        },
        voiceRow: { flexDirection: 'row', alignItems: 'center', marginTop: 8 },
        list: { padding: 16, flexGrow: 1 },
        bubble: {
            maxWidth: '80%',
            borderRadius: R.card,
            padding: 12,
            marginBottom: 10,
        },
        mine: { alignSelf: 'flex-end', backgroundColor: c.primary },
        theirs: { alignSelf: 'flex-start', backgroundColor: c.surface, borderWidth: 1, borderColor: c.border },
        mineText: { color: c.onPrimary, fontSize: 15, lineHeight: 20 },
        theirsText: { color: c.text, fontSize: 15, lineHeight: 20 },
        inputBar: {
            flexDirection: 'row',
            alignItems: 'center',
            padding: 12,
            borderTopWidth: 1,
            borderTopColor: c.border,
            backgroundColor: c.tabBar,
        },
        input: {
            flex: 1,
            height: 46,
            borderRadius: R.input,
            borderWidth: 1,
            borderColor: c.border,
            backgroundColor: c.surface,
            color: c.text,
            paddingHorizontal: 14,
            fontSize: 15,
        },
        sendBtn: {
            marginLeft: 8,
            paddingHorizontal: 16,
            height: 46,
            borderRadius: R.button,
            backgroundColor: c.primary,
            justifyContent: 'center',
        },
        sendText: { color: c.onPrimary, fontWeight: '700' },
    });
