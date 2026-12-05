import React, { useEffect, useState } from 'react';
import { View, Text, Alert, ActivityIndicator } from 'react-native';
import * as DocumentPicker from 'expo-document-picker';
import {
    useAudioRecorder,
    useAudioRecorderState,
    AudioModule,
    RecordingPresets,
    setAudioModeAsync,
} from 'expo-audio';
import { useApp } from '../context/AppContext';
import { useTheme } from '../context/ThemeContext';
import { api } from '../api';
import { Screen, Header, Title, Body, Caption, Card, Chip, Row, Button, Empty } from '../components/ui';
import { C } from '../theme';
import { SOURCE_LABEL } from '../utils';

const TEXT_TYPES = [
    { type: 'chat_export', title: 'Chat export', sub: 'Pick a .txt or .md file', mode: 'text' },
    { type: 'letter_note', title: 'Letters and notes', sub: 'Pick a .txt or .md file', mode: 'text' },
    { type: 'voice_note', title: 'Voice recording', sub: 'Record now or pick an audio file', mode: 'audio' },
    { type: 'call_recording', title: 'Call recording', sub: 'Pick an audio file or record', mode: 'audio' },
];

const AUDIO_PICKER = ['audio/wav', 'audio/x-wav', 'audio/mpeg', 'audio/mp3', 'audio/mp4', 'audio/x-m4a', 'audio/m4a', 'audio/aac', 'audio/ogg', 'audio/webm'];
const TEXT_PICKER = ['text/plain', 'text/markdown', 'text/x-markdown', 'application/octet-stream'];

export function AddMemoryScreen({ navigation }) {
    const { personas, resetDraft } = useApp();
    const [consent, setConsent] = useState(false);
    const [chosenId, setChosenId] = useState(null);
    const activeId = chosenId ?? personas[0]?.persona_id;
    const [navigating, setNavigating] = useState(false);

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

    const start = (sourceType, mode) => {
        if (!consent) return Alert.alert('Confirm consent', 'Tick the consent box first.');
        if (navigating) return;
        setNavigating(true);
        navigation.navigate('Processing', { personaId: activeId, sourceType, mode });
        setNavigating(false);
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

            {TEXT_TYPES.map((s) => (
                <Card key={s.type} onPress={() => start(s.type, s.mode)}>
                    <Text style={{ color: C.cream, fontSize: 15, fontWeight: '600' }}>{s.title}</Text>
                    <Caption>{s.sub}</Caption>
                </Card>
            ))}
        </Screen>
    );
}

const AUDIO_STATUS_STAGES = ['queued', 'transcribing', 'extracting', 'ready'];
const TEXT_STATUS_STAGES = ['queued', 'extracting', 'ready'];

function RecordingPanel({ onRecorded, disabled }) {
    const { colors } = useTheme();
    const audioRecorder = useAudioRecorder({ ...RecordingPresets.HIGH_QUALITY, directory: 'document' });
    const recorderState = useAudioRecorderState(audioRecorder);
    const [permissionDenied, setPermissionDenied] = useState(false);
    const [elapsed, setElapsed] = useState(0);

    useEffect(() => {
        (async () => {
            const res = await AudioModule.requestRecordingPermissionsAsync();
            if (!res.granted) setPermissionDenied(true);
            await setAudioModeAsync({ playsInSilentMode: true, allowsRecording: true }).catch(() => {});
        })();
    }, []);

    useEffect(() => {
        if (!recorderState.isRecording) {
            setElapsed(0);
            return undefined;
        }
        const t = setInterval(() => setElapsed((e) => e + 1), 1000);
        return () => clearInterval(t);
    }, [recorderState.isRecording]);

    if (permissionDenied) {
        return <Caption style={{ marginVertical: 12, color: colors.danger }}>Microphone permission denied. Enable it in system settings to record.</Caption>;
    }

    const startRecording = async () => {
        try {
            await audioRecorder.prepareToRecordAsync();
            audioRecorder.record();
        } catch (e) {
            Alert.alert('Could not start recording', e.message);
        }
    };

    const stopRecording = async () => {
        try {
            await audioRecorder.stop();
            const uri = audioRecorder.uri;
            if (!uri) {
                Alert.alert('Recording failed', 'No audio file was produced.');
                return;
            }
            onRecorded({ uri, name: `recording-${Date.now()}.m4a`, mimeType: 'audio/x-m4a' });
        } catch (e) {
            Alert.alert('Could not stop recording', e.message);
        }
    };

    if (recorderState.isRecording) {
        return (
            <View style={{ marginVertical: 12 }}>
                <Caption style={{ marginBottom: 8 }}>Recording… {elapsed}s</Caption>
                <Button title="Stop and upload" onPress={stopRecording} disabled={disabled} />
            </View>
        );
    }

    return (
        <View style={{ marginVertical: 12 }}>
            <Button title="Record audio now" variant="secondary" onPress={startRecording} disabled={disabled} />
        </View>
    );
}

export function ProcessingScreen({ route, navigation }) {
    const { personaId, sourceType, mode } = route.params;
    const [upload, setUpload] = useState(null);
    const [status, setStatus] = useState(null);
    const [error, setError] = useState(null);
    const [uploading, setUploading] = useState(false);
    const [failedStage, setFailedStage] = useState(null);

    const isAudio = mode === 'audio';
    const stages = isAudio ? AUDIO_STATUS_STAGES : TEXT_STATUS_STAGES;

    const doUpload = async (file) => {
        setError(null);
        setUploading(true);
        try {
            const u = await api.uploadMemory({ personaId, sourceType, file });
            setUpload(u);
            setStatus(u.status);
        } catch (e) {
            const title = e.status === 413 ? 'File too large' : e.status === 415 ? 'Unsupported file type' : 'Upload failed';
            setError(`${title}: ${e.message}`);
        } finally {
            setUploading(false);
        }
    };

    const pickText = async () => {
        const res = await DocumentPicker.getDocumentAsync({ type: TEXT_PICKER, copyToCacheDirectory: true });
        if (res.canceled || !res.assets?.length) return;
        const asset = res.assets[0];
        await doUpload({ uri: asset.uri, name: asset.name, mimeType: asset.mimeType ?? 'text/plain' });
    };

    const pickAudio = async () => {
        const res = await DocumentPicker.getDocumentAsync({ type: AUDIO_PICKER, copyToCacheDirectory: true });
        if (res.canceled || !res.assets?.length) return;
        const asset = res.assets[0];
        await doUpload({ uri: asset.uri, name: asset.name, mimeType: asset.mimeType ?? 'audio/mp4' });
    };

    useEffect(() => {
        if (!upload || status === 'ready' || status === 'failed') return undefined;
        const t = setInterval(async () => {
            try {
                const s = await api.getUploadStatus(upload.upload_id);
                setStatus(s.status);
                if (s.status === 'failed') {
                    setFailedStage(s.status);
                    setError(s.error_message ?? 'Processing failed.');
                }
            } catch (e) {
                setError(e.message);
            }
        }, 2000);
        return () => clearInterval(t);
    }, [upload, status]);

    const idx = stages.findIndex((k) => k === status);

    return (
        <Screen scroll>
            <Header title="Reading your upload" onBack={navigation.goBack} />
            <Title>{SOURCE_LABEL[sourceType]}</Title>
            <Body style={{ marginBottom: 12 }}>
                Processing runs on the backend. You can leave this screen and come back.
            </Body>

            {!upload && (
                <>
                    {isAudio ? (
                        <>
                            <Caption style={{ marginBottom: 8 }}>Record something, or pick an audio file (wav, mp3, m4a, ogg, webm — up to 25 MB / 10 min):</Caption>
                            <RecordingPanel onRecorded={doUpload} disabled={uploading} />
                            <Button title="Pick an audio file" variant="secondary" onPress={pickAudio} disabled={uploading} style={{ marginTop: 8 }} />
                        </>
                    ) : (
                        <>
                            <Caption style={{ marginBottom: 8 }}>Pick a .txt or .md file (up to 25 MB):</Caption>
                            <Button title="Pick a text file" onPress={pickText} disabled={uploading} />
                        </>
                    )}
                </>
            )}

            {uploading && (
                <View style={{ flexDirection: 'row', alignItems: 'center', marginVertical: 12 }}>
                    <ActivityIndicator color={C.terracotta} />
                    <Caption style={{ marginLeft: 8 }}>Uploading…</Caption>
                </View>
            )}

            {upload && (
                <>
                    {stages.map((key) => (
                        <View key={key} style={{ flexDirection: 'row', alignItems: 'center', marginBottom: 12 }}>
                            <Text style={{ color: key === status ? C.cream : idx > stages.indexOf(key) ? C.terracotta : C.mist, width: 22 }}>
                                {idx > stages.indexOf(key) ? '✓' : key === status ? '•' : '○'}
                            </Text>
                            <Caption style={{ color: idx >= stages.indexOf(key) ? C.cream : C.mist }}>
                                {key === 'queued' ? 'Queued' : key === 'transcribing' ? 'Transcribing audio' : key === 'extracting' ? 'Extracting memories' : 'Ready to review'}
                            </Caption>
                        </View>
                    ))}
                </>
            )}

            {!!error && <Caption style={{ color: C.terracotta, marginTop: 8 }}>{error}</Caption>}
            {upload && status === 'failed' && (
                <Caption style={{ marginTop: 8 }}>The backend reported the stage it failed at — see the message above.</Caption>
            )}

            <Button
                title="Review memories"
                disabled={status !== 'ready' || !upload}
                onPress={() => navigation.replace('MemoryReview', { uploadId: upload.upload_id, personaId })}
                style={{ marginTop: 20 }}
            />
        </Screen>
    );
}

export function MemoryReviewScreen({ route, navigation }) {
    const { uploadId, personaId } = route.params;
    const { approveMemories } = useApp();
    const [items, setItems] = useState([]);
    const [picked, setPicked] = useState({});
    const [opts, setOpts] = useState({ hideDates: false });
    const [saving, setSaving] = useState(false);
    const [error, setError] = useState(null);

    useEffect(() => {
        api
            .getCandidates(uploadId)
            .then((list) => {
                setItems(list);
                setPicked(Object.fromEntries(list.map((i) => [i.memory_id, true])));
            })
            .catch((e) => setError(e.message));
    }, [uploadId]);

    const chosen = items.filter((i) => picked[i.memory_id]);
    const toMain = () => navigation.reset({ index: 0, routes: [{ name: 'Main' }] });

    const save = async () => {
        try {
            setSaving(true);
            setError(null);
            await approveMemories(personaId, chosen, { ...opts, discard_rest: true });
            Alert.alert('Saved', `${chosen.length} ${chosen.length === 1 ? 'memory' : 'memories'} kept and added to the persona's memory.`);
            toMain();
        } catch (e) {
            setSaving(false);
            setError(e.message);
        }
    };

    return (
        <Screen scroll>
            <Header title="Review before saving" onBack={navigation.goBack} />
            <Body style={{ marginBottom: 16 }}>
                Switch off anything you do not want kept. Approved memories are saved into the persona's memory layer; rejected ones are discarded.
            </Body>

            {!!error && <Caption style={{ color: C.terracotta, marginBottom: 12 }}>{error}</Caption>}

            {items.length === 0 ? (
                <Empty text="Nothing to review yet. The backend has not produced memories for this upload." />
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
            <Row title="Hide dates" value={opts.hideDates} onValueChange={(v) => setOpts((o) => ({ ...o, hideDates: v }))} />

            <Button
                title={`Approve ${chosen.length} ${chosen.length === 1 ? 'memory' : 'memories'}`}
                disabled={chosen.length === 0 || saving}
                onPress={save}
                style={{ marginTop: 16 }}
            />
            <Button title="Discard all" variant="ghost" onPress={toMain} style={{ marginTop: 8 }} />
        </Screen>
    );
}
