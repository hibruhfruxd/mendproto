import React from 'react';
import { View, FlatList } from 'react-native';
import { useApp } from '../context/AppContext';
import { Screen, Title, Body, Caption, Card, Avatar, Empty, Button } from '../components/ui';
import { timeAgo } from '../utils';

export function PersonasScreen({ navigation }) {
    const { personas, resetDraft } = useApp();

    const newPersona = () => {
        resetDraft();
        navigation.navigate('PersonaIdentity');
    };

    return (
        <Screen>
            <Title>Personas</Title>
            <FlatList
                data={personas}
                keyExtractor={(p) => p.persona_id}
                style={{ flex: 1 }}
                ListEmptyComponent={<Empty text="No personas yet." />}
                renderItem={({ item }) => (
                    <Card onPress={() => navigation.navigate('PersonaChat', { personaId: item.persona_id })}>
                        <View style={{ flexDirection: 'row', alignItems: 'center' }}>
                            <Avatar letter={item.avatar_initial} />
                            <View style={{ marginLeft: 12, flex: 1 }}>
                                <Body style={{ fontWeight: '600' }}>{item.display_name} (AI)</Body>
                                <Caption>
                                    {item.relationship_label} ·{' '}
                                    {item.last_talked_at ? `Last chat ${timeAgo(item.last_talked_at)}` : 'Not chatted yet'}
                                </Caption>
                            </View>
                        </View>
                    </Card>
                )}
            />
            <Button title="Create a persona" onPress={newPersona} style={{ marginTop: 12 }} />
        </Screen>
    );
}