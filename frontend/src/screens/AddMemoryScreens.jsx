import React, { useEffect, useState } from 'react';
import { View, Text, Alert } from 'react-native';
import { useApp } from '../context/AppContext';
import { api } from '../api';
import { Screen, Header, Title, Body, Caption, Card, Chip, Row, Button, Empty } from '../components/ui';
import { C } from '../theme';
import { SOURCE_LABEL, UPLOAD_CONSENT } from '../utils';

const SOURCES = [
    { type: 'chat_export', title: 'Chat export', sub: 'WhatsApp or Telegram' },
    { type: 'voice_note', title: 'Voice recording', sub: 'Record or upload' },
    { type: 'call_recording', title: 'Call recording', sub: 'Two-way audio' },
    { type: 'video', title: 'Video', sub: 'Audio is extracted' },
    { type: 'letter_note', title: 'Letters and notes', sub: 'PDF, text or photo' },
];

export function AddMemoryScreen({ navigation }) {
    const { personas, resetDraft } = useApp();
    const [consent, setConsent] = useState(false);
    const [chosenId, setChosenId] = useState(null);
    const activeId = chosenId ?? personas[0]?.persona_id;

    if (personas.length === 0) {
        return (
            <Screen>
                <Header title="Add memory" onBack={navigation.goBack} />
                <Empty text="Create a persona first. Memories belong to a persona.">
                    <Button
                        title="Create a persona"
                        onPress={() => {
                            resetDraft();
                            navigation.navigate('PersonaIdentity');
                        }}
                        style={{ marginTop: 16 }}
                    />
                </Empty>
            </Screen>
        );
    }

    const start = (sourceType) => {
        if (!consent) return Alert.alert('Confirm consent', 'Tick the consent box first.');
        navigation.navigate('Processing', { personaId: activeId, sourceType });
    };

    return (
        <Screen scroll>
            <Header title="Add a memory" onBack={navigation.goBack} />
            <Title>Add memories</Title>
            <Body style={{ marginBottom: 16 }}>Choose what to share. Nothing is read until you approve it.</Body>

            <Caption style={{ marginBottom: 6 }}>For which persona?</Caption>
            <View style={{ flexDirection: 'row', flexWrap: 'wrap', marginBottom: 16 }}>
                {personas.map((p) => (
                    <Chip
                        key={p.persona_id}
                        label={p.display_name}
                        selected={activeId === p.persona_id}
                        onPress={() => setChosenId(p.persona_id)}
                    />
                ))}
            </View>

            <Row
                title="I own the rights to this data"
                subtitle="And I understand the persona is AI, not a real person."
                value={consent}
                onValueChange={setConsent}
            />

            {SOURCES.map((s) => (
                <Card key={s.type} onPress={() => start(s.type)}>
                    <Text style={{ color: C.cream, fontSize: 15, fontWeight: '600' }}>{s.title}</Text>
                    <Caption>{s.sub}</Caption>
                </Card>
            ))}
        </Screen>
    );
}

const STAGES = [
    ['uploaded', 'Uploaded'],
    ['queued', 'Queued'],
    ['extracting', 'Extracting text and audio'],
    ['enhancing', 'Cleaning and enhancing'],
    ['embedding', 'Building memory index'],
    ['ready_for_training', 'Ready to review'],
];

export function ProcessingScreen({ route, navigation }) {
    const { personaId, sourceType } = route.params;
    const [upload, setUpload] = useState(null);
    const [status, setStatus] = useState('uploaded');
    const [error, setError] = useState(null);

    useEffect(() => {
        let alive = true;
        api
            .uploadMemory({ personaId, sourceType, file: null, consent: UPLOAD_CONSENT })
            .then((u) => {
                if (!alive) return;
                setUpload(u);
                setStatus(u.status);
            })
            .catch((e) => alive && setError(e.message));
        return () => {
            alive = false;
        };
    }, [personaId, sourceType]);

    useEffect(() => {
        if (!upload || status === 'ready_for_training' || status === 'failed') return;
        const t = setInterval(async () => {
            try {
                const s = await api.getUploadStatus(upload.upload_id);
                setStatus(s.status);
                if (s.error_message) setError(s.error_message);
            } catch (e) {
                setError(e.message);
            }
        }, 2000);
        return () => clearInterval(t);
    }, [upload, status]);

    const idx = STAGES.findIndex(([k]) => k === status);

    return (
        <Screen scroll>
            <Header title="Reading your upload" onBack={navigation.goBack} />
            <Title>{SOURCE_LABEL[sourceType]}</Title>
            <Body style={{ marginBottom: 20 }}>
                Processing runs on the backend pipeline. You can leave this screen and come back.
            </Body>

            {STAGES.map(([key, label], i) => (
                <View key={key} style={{ flexDirection: 'row', alignItems: 'center', marginBottom: 12 }}>
                    <Text style={{ color: i < idx ? C.terracotta : i === idx ? C.cream : C.mist, width: 22 }}>
                        {i < idx ? '✓' : i === idx ? '•' : '○'}
                    </Text>
                    <Caption style={{ color: i <= idx ? C.cream : C.mist }}>{label}</Caption>
                </View>
            ))}

            {!!error && <Caption style={{ color: C.terracotta, marginTop: 8 }}>{error}</Caption>}
            {!upload && !error && <Caption style={{ marginTop: 8 }}>Creating upload…</Caption>}

            <Button
                title="Review memories"
                disabled={status !== 'ready_for_training' || !upload}
                onPress={() => navigation.replace('MemoryReview', { uploadId: upload.upload_id, personaId })}
                style={{ marginTop: 20 }}
            />
            <Button
                title="Pause"
                variant="secondary"
                disabled={!upload}
                onPress={async () => {
                    await api.pauseUpload(upload.upload_id);
                    Alert.alert('Paused', 'Processing will pause after the current step.');
                }}
                style={{ marginTop: 12 }}
            />
        </Screen>
    );
}

export function MemoryReviewScreen({ route, navigation }) {
    const { uploadId, personaId } = route.params;
    const { approveMemories } = useApp();
    const [items, setItems] = useState([]);
    const [picked, setPicked] = useState({});
    const [opts, setOpts] = useState({ redactNames: true, blurFaces: false, hideDates: false });
    const [saving, setSaving] = useState(false);

    useEffect(() => {
        api
            .getCandidates(uploadId)
            .then((list) => {
                setItems(list);
                setPicked(Object.fromEntries(list.map((i) => [i.memory_id, true])));
            })
            .catch((e) => Alert.alert('Could not load memories', e.message));
    }, [uploadId]);

    const chosen = items.filter((i) => picked[i.memory_id]);
    const toMain = () => navigation.reset({ index: 0, routes: [{ name: 'Main' }] });

    const save = async () => {
        try {
            setSaving(true);
            await approveMemories(personaId, chosen, opts);
            toMain();
        } catch (e) {
            setSaving(false);
            Alert.alert('Could not save', e.message);
        }
    };

    return (
        <Screen scroll>
            <Header title="Review before saving" onBack={navigation.goBack} />
            <Body style={{ marginBottom: 16 }}>Switch off anything you do not want kept.</Body>

            {items.length === 0 ? (
                <Empty text="Nothing to review yet. The pipeline has not produced memories for this upload." />
            ) : (
                items.map((i) => (
                    <Row
                        key={i.memory_id}
                        title={i.title || 'Untitled memory'}
                        subtitle={`${SOURCE_LABEL[i.source_type]}${i.persona_response ? ` · ${i.persona_response.slice(0, 60)}` : ''}`}
                        value={!!picked[i.memory_id]}
                        onValueChange={(v) => setPicked((p) => ({ ...p, [i.memory_id]: v }))}
                    />
                ))
            )}

            <Caption style={{ marginVertical: 12 }}>Privacy options</Caption>
            <Row title="Redact names" value={opts.redactNames} onValueChange={(v) => setOpts((o) => ({ ...o, redactNames: v }))} />
            <Row title="Blur faces" value={opts.blurFaces} onValueChange={(v) => setOpts((o) => ({ ...o, blurFaces: v }))} />
            <Row title="Hide dates" value={opts.hideDates} onValueChange={(v) => setOpts((o) => ({ ...o, hideDates: v }))} />

            <Button
                title={`Save ${chosen.length} memories`}
                disabled={chosen.length === 0 || saving}
                onPress={save}
                style={{ marginTop: 16 }}
            />
            <Button title="Discard all" variant="ghost" onPress={toMain} style={{ marginTop: 8 }} />
        </Screen>
    );
}