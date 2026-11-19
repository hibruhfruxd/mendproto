import React, { useState } from 'react';
import { View, Alert } from 'react-native';
import { useApp } from '../context/AppContext';
import { api } from '../api';
import { Screen, Header, Title, Body, Caption, Card, Row, Chip, Stat } from '../components/ui';

export function ProfileScreen({ navigation }) {
    const { user, personas, memories } = useApp();
    return (
        <Screen scroll>
            <Title>Profile</Title>
            <Card>
                <Body style={{ fontWeight: '600', fontSize: 18 }}>{user?.full_name}</Body>
                <Caption>{user?.email}</Caption>
            </Card>

            <View style={{ flexDirection: 'row', gap: 12, marginBottom: 16 }}>
                <Stat label="Memories" value={memories.length} />
                <Stat label="Personas" value={personas.length} />
                <Stat label="Shared" value={0} />
            </View>

            <Row title="My personas" subtitle="Manage and pause" onPress={() => navigation.navigate('Personas')} />
            <Row title="Privacy and data" subtitle="Who sees what, export, auto-delete" onPress={() => navigation.navigate('Privacy')} />
            <Row title="Settings" subtitle="Notifications, lock, help" onPress={() => navigation.navigate('Settings')} />
            <Row title="Subscription" subtitle="Free plan" />
        </Screen>
    );
}

const AUTO_DELETE = ['1 year', '2 years', '5 years', 'Never'];

export function PrivacyScreen({ navigation }) {
    const { user } = useApp();
    const [autoDelete, setAutoDelete] = useState('2 years');

    const choose = async (v) => {
        setAutoDelete(v);
        await api.updatePrivacy(user.user_id, { autoDelete: v });
    };

    const download = async () => {
        await api.exportData(user.user_id);
        Alert.alert('Export requested', 'The data zip will be ready once the backend is connected.');
    };

    return (
        <Screen scroll>
            <Header title="Privacy and data" onBack={navigation.goBack} />
            <Row title="Who can see personas" subtitle="Only me" />
            <Row title="Download my data" subtitle="Zip of everything" onPress={download} />

            <Caption style={{ marginVertical: 12 }}>Auto-delete memories</Caption>
            <View style={{ flexDirection: 'row', flexWrap: 'wrap' }}>
                {AUTO_DELETE.map((v) => (
                    <Chip key={v} label={v} selected={autoDelete === v} onPress={() => choose(v)} />
                ))}
            </View>

            <Caption style={{ marginTop: 16 }}>
                Your data, your call. Revoking consent removes the memory from every persona.
            </Caption>
        </Screen>
    );
}