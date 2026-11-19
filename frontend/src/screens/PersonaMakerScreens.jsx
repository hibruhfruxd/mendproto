import React, { useState } from 'react';
import { View, Alert } from 'react-native';
import { useApp } from '../context/AppContext';
import { Screen, Header, Title, Caption, Card, Body, Chip, Field, Level, Row, Button } from '../components/ui';

const RELATIONS = ['Parent', 'Friend', 'Partner', 'Mentor', 'Myself'];
const TONES = ['Warm', 'Funny', 'Calm', 'Direct', 'Poetic'];
const LIMITS = [
    [15, '15 min'],
    [30, '30 min'],
    [60, '1 hour'],
    [0, 'Unlimited'],
];

export function PersonaIdentityScreen({ navigation }) {
    const { draft, updateDraft } = useApp();
    const canNext = draft.name.trim() && draft.relationship;

    return (
        <Screen scroll>
            <Header title="1 / 4" onBack={navigation.goBack} />
            <Title>Who is this persona?</Title>
            <Field label="Name" value={draft.name} onChangeText={(name) => updateDraft({ name })} placeholder="e.g. Mum" />
            <Caption style={{ marginBottom: 6 }}>Relationship</Caption>
            <View style={{ flexDirection: 'row', flexWrap: 'wrap', marginBottom: 16 }}>
                {RELATIONS.map((r) => (
                    <Chip
                        key={r}
                        label={r}
                        selected={draft.relationship === r}
                        onPress={() => updateDraft({ relationship: r })}
                    />
                ))}
            </View>
            <Field
                label="Why create it?"
                value={draft.reason}
                onChangeText={(reason) => updateDraft({ reason })}
                placeholder="To hear her advice"
            />
            <Button title="Next" disabled={!canNext} onPress={() => navigation.navigate('PersonaPersonality')} />
        </Screen>
    );
}

export function PersonaPersonalityScreen({ navigation }) {
    const { draft, updateDraft } = useApp();
    return (
        <Screen scroll>
            <Header title="2 / 4" onBack={navigation.goBack} />
            <Title>Voice and personality</Title>
            <View style={{ flexDirection: 'row', flexWrap: 'wrap', marginBottom: 16 }}>
                {TONES.map((t) => (
                    <Chip key={t} label={t} selected={draft.tone === t} onPress={() => updateDraft({ tone: t })} />
                ))}
            </View>
            <Level label="Formality" value={draft.formality} onChange={(formality) => updateDraft({ formality })} />
            <Level label="Humour" value={draft.humour} onChange={(humour) => updateDraft({ humour })} />
            <Level label="Memory depth" value={draft.memoryDepth} onChange={(memoryDepth) => updateDraft({ memoryDepth })} />
            <Field
                label="Favourite phrases (comma separated)"
                value={draft.phrases}
                onChangeText={(phrases) => updateDraft({ phrases })}
                placeholder="beta, khana kha liya?"
            />
            <Button title="Next" onPress={() => navigation.navigate('PersonaBoundaries')} />
        </Screen>
    );
}

export function PersonaBoundariesScreen({ navigation }) {
    const { draft, updateDraft } = useApp();
    const [topicInput, setTopicInput] = useState(draft.avoidTopics.join(', '));

    const onTopics = (v) => {
        setTopicInput(v);
        updateDraft({ avoidTopics: v.split(',').map((s) => s.trim()).filter(Boolean) });
    };

    return (
        <Screen scroll>
            <Header title="3 / 4" onBack={navigation.goBack} />
            <Title>Set boundaries</Title>
            <Field
                label="Avoid topics (comma separated)"
                value={topicInput}
                onChangeText={onTopics}
                placeholder="Illness, money"
            />

            <Row title="No invented facts" subtitle="Only approved memories" value={true} />
            <Row title="Always label as AI" subtitle="Cannot be turned off" value={true} />

            <Caption style={{ marginVertical: 12 }}>Time limit per day</Caption>
            <View style={{ flexDirection: 'row', flexWrap: 'wrap', marginBottom: 16 }}>
                {LIMITS.map(([v, label]) => (
                    <Chip
                        key={v}
                        label={label}
                        selected={draft.timeLimitMin === v}
                        onPress={() => updateDraft({ timeLimitMin: v })}
                    />
                ))}
            </View>

            <Button title="Next" onPress={() => navigation.navigate('PersonaReady')} />
        </Screen>
    );
}

export function PersonaReadyScreen({ navigation }) {
    const { draft, createPersona } = useApp();
    const [ownsRights, setOwnsRights] = useState(false);
    const [knowsAI, setKnowsAI] = useState(false);
    const [busy, setBusy] = useState(false);
    const ready = ownsRights && knowsAI && !!draft.name.trim();

    const start = async () => {
        try {
            setBusy(true);
            const p = await createPersona({
                owns_data_rights: ownsRights,
                acknowledges_ai_not_real_person: knowsAI,
            });
            navigation.reset({
                index: 1,
                routes: [{ name: 'Main' }, { name: 'PersonaChat', params: { personaId: p.persona_id } }],
            });
        } catch (e) {
            setBusy(false);
            Alert.alert('Could not create persona', e.message);
        }
    };

    return (
        <Screen scroll>
            <Header title="4 / 4" onBack={navigation.goBack} />
            <Title>Persona ready</Title>
            <Card>
                <Caption>Built from</Caption>
                <Body>
                    {draft.name || 'Unnamed'} · {draft.relationship || 'No relationship set'}
                </Body>
            </Card>
            <Row
                title="I own the rights to the data I add"
                subtitle="Consent is required"
                value={ownsRights}
                onValueChange={setOwnsRights}
            />
            <Row
                title="I understand this persona is AI, not a real person"
                value={knowsAI}
                onValueChange={setKnowsAI}
            />
            <Button title="Start chatting" disabled={!ready || busy} onPress={start} style={{ marginTop: 16 }} />
        </Screen>
    );
}