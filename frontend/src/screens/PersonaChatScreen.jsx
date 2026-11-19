import React, { useEffect, useMemo, useState } from 'react';
import { View, Text, FlatList, Pressable, Alert, KeyboardAvoidingView, Platform, TextInput, StyleSheet } from 'react-native';
import { useApp } from '../context/AppContext';
import { useTheme } from '../context/ThemeContext';
import { Header, Caption, Empty } from '../components/ui';
import { R } from '../theme';

export function PersonaChatScreen({ route, navigation }) {
    const { personaId } = route.params;
    const { personas, chats, loadChat, sendChat } = useApp();
    const { colors } = useTheme();
    const styles = useMemo(() => makeStyles(colors), [colors]);

    const [text, setText] = useState('');
    const [sending, setSending] = useState(false);

    const persona = personas.find((p) => p.persona_id === personaId);
    const messages = chats[personaId] || [];

    useEffect(() => {
        loadChat(personaId).catch((e) => Alert.alert('Could not load chat', e.message));
    }, [personaId, loadChat]);

    const send = async () => {
        const t = text.trim();
        if (!t || sending) return;
        setText('');
        setSending(true);
        try {
            await sendChat(personaId, t);
        } catch (e) {
            Alert.alert('Message not sent', e.message);
        } finally {
            setSending(false);
        }
    };

    const canSend = !!text.trim() && !sending;

    return (
        <KeyboardAvoidingView style={styles.root} behavior={Platform.OS === 'ios' ? 'padding' : undefined}>
            <Header
                title={persona ? `${persona.display_name} (AI)` : 'Persona'}
                onBack={navigation.goBack}
            />
            <Caption style={styles.subtitle}>AI persona · always labelled as AI</Caption>

            <FlatList
                data={messages}
                keyExtractor={(m) => String(m.id)}
                contentContainerStyle={styles.list}
                ListEmptyComponent={<Empty text="No messages yet. Say something to start the conversation." />}
                renderItem={({ item }) => {
                    const mine = item.sender === 'user';
                    return (
                        <View style={[styles.bubble, mine ? styles.mine : styles.theirs]}>
                            <Text style={mine ? styles.mineText : styles.theirsText}>{item.text}</Text>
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
    subtitle: { textAlign: 'center', marginBottom: 8 },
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