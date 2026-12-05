import React, { useState } from 'react';
import { Alert } from 'react-native';
import { useApp } from '../context/AppContext';
import { Screen, Header, Title, Body, Row, Button } from '../components/ui';

export function ConsentSettingsScreen({ navigation }) {
    const { saveConsent } = useApp();
    const [prefs, setPrefs] = useState({
        storeMemories: false,
        voice: false,
        personaSharing: false,
        improve: false,
    });
    const set = (k) => (v) => setPrefs((p) => ({ ...p, [k]: v }));

    const save = async () => {
        try {
            await saveConsent(prefs);
            navigation.reset({ index: 0, routes: [{ name: 'Main' }] });
        } catch (e) {
            Alert.alert('Could not save', e.message);
        }
    };

    return (
        <Screen scroll>
            <Header title="Consent settings" />
            <Title>Your consent settings</Title>
            <Body style={{ marginBottom: 20 }}>
                Change these any time. Everything starts switched off except what you allow.
            </Body>
            <Row
                title="Store memories"
                subtitle="Text, photos, notes"
                value={prefs.storeMemories}
                onValueChange={set('storeMemories')}
            />
            <Row
                title="Voice recordings"
                subtitle="Needed for voice personas"
                value={prefs.voice}
                onValueChange={set('voice')}
            />
            <Row
                title="Persona sharing"
                subtitle="Let family view a persona"
                value={prefs.personaSharing}
                onValueChange={set('personaSharing')}
            />
            <Row
                title="Improve mendly"
                subtitle="Share anonymous usage"
                value={prefs.improve}
                onValueChange={set('improve')}
            />
            <Button title="Save my choices" onPress={save} style={{ marginTop: 16 }} />
        </Screen>
    );
}