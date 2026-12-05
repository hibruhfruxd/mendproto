import React, { useState } from 'react';
import { Alert } from 'react-native';
import { useApp } from '../context/AppContext';
import { Screen, Header, Title, Body, Caption, Row, Button, Empty } from '../components/ui';
import { VOICE_CONSENT } from '../constants/voiceConsent';

export function VoiceConsentScreen({ route, navigation }) {
    const { personaId } = route.params;
    const { personas, setPersonaVoice } = useApp();
    const { colors } = useTheme();
    const persona = personas.find((p) => p.persona_id === personaId);

    const [acknowledged, setAcknowledged] = useState(false);
    const [saving, setSaving] = useState(false);

    if (!persona) {
        return (
            <Screen>
                <Header title="Voice consent" onBack={navigation.goBack} />
                <Empty text="Persona not found." />
            </Screen>
        );
    }

    const enable = async () => {
        if (!acknowledged) {
            return Alert.alert('Consent required', 'Tick the acknowledgment first.');
        }
        try {
            setSaving(true);
            await setPersonaVoice(personaId, true);
            navigation.goBack();
        } catch (e) {
            setSaving(false);
            Alert.alert('Could not enable voice', e.message);
        }
    };

    return (
        <Screen scroll>
            <Header title="Voice consent" onBack={navigation.goBack} />
            <Title>{VOICE_CONSENT.title}</Title>
            <Caption style={{ marginBottom: 16 }}>{persona.display_name}</Caption>

            <Body style={{ marginBottom: 16 }}>{VOICE_CONSENT.intro}</Body>
            {VOICE_CONSENT.bullets.map((b) => (
                <Body key={b} style={{ marginBottom: 12 }}>
                    {'\u2022'} {b}
                </Body>
            ))}

            <Row
                title="I consent"
                subtitle={VOICE_CONSENT.acknowledge}
                value={acknowledged}
                onValueChange={setAcknowledged}
            />

            <Caption style={{ marginTop: 12 }}>{VOICE_CONSENT.notReadyHint}</Caption>
            <Button
                title={VOICE_CONSENT.consentSettingsCta}
                variant="ghost"
                onPress={() => navigation.navigate('ConsentSettings')}
                style={{ marginTop: 4 }}
            />

            <Button
                title={VOICE_CONSENT.enableCta}
                onPress={enable}
                disabled={saving}
                style={{ marginTop: 16 }}
            />
            <Button
                title={VOICE_CONSENT.cancelCta}
                variant="ghost"
                onPress={() => navigation.goBack()}
                style={{ marginTop: 8 }}
            />
        </Screen>
    );
}
