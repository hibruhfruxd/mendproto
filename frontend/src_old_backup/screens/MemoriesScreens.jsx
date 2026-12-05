import React, { useState } from 'react';
import { View, FlatList, Alert } from 'react-native';
import { useApp } from '../context/AppContext';
import { Screen, Header, Title, Body, Caption, Card, Field, Chip, Empty, Button } from '../components/ui';
import { SOURCE_LABEL, dateLabel } from '../utils';

const GROUPS = {
  all: null,
  voice: ['voice_note', 'call_recording'],
  chats: ['chat_export'],
  notes: ['letter_note'],
  video: ['video'],
};
const FILTERS = [
  ['all', 'All'],
  ['voice', 'Voice'],
  ['chats', 'Chats'],
  ['notes', 'Notes'],
  ['video', 'Video'],
];

export function MemoriesScreen({ navigation }) {
  const { memories, personas } = useApp();
  const [q, setQ] = useState('');
  const [filter, setFilter] = useState('all');

  const list = memories.filter((m) => {
    const group = GROUPS[filter];
    const sourceOk = !group || group.includes(m.source_type);
    const textOk = (m.title || '').toLowerCase().includes(q.trim().toLowerCase());
    return sourceOk && textOk;
  });

  return (
    <Screen style={{ paddingTop: 56 }}>
      <Title>Memories</Title>
      <Field label="Search" placeholder="Search memories" value={q} onChangeText={setQ} />
      <View style={{ flexDirection: 'row', flexWrap: 'wrap', marginBottom: 12 }}>
        {FILTERS.map(([k, l]) => (
          <Chip key={k} label={l} selected={filter === k} onPress={() => setFilter(k)} />
        ))}
      </View>
      <FlatList
        data={list}
        keyExtractor={(m) => m.memory_id}
        style={{ flex: 1 }}
        ListEmptyComponent={<Empty text="No memories yet. Add one from Home." />}
        renderItem={({ item }) => {
          const p = personas.find((x) => x.persona_id === item.persona_id);
          return (
            <Card onPress={() => navigation.navigate('MemoryDetail', { memoryId: item.memory_id })}>
              <Body style={{ fontWeight: '600' }}>{item.title || 'Untitled memory'}</Body>
              <Caption>
                {SOURCE_LABEL[item.source_type]} · {p?.display_name ?? 'Unlinked'} · {dateLabel(item.created_at)}
              </Caption>
            </Card>
          );
        }}
      />
    </Screen>
  );
}

export function MemoryDetailScreen({ route, navigation }) {
  const { memoryId } = route.params;
  const { memories, personas, revokeMemory } = useApp();
  const m = memories.find((x) => x.memory_id === memoryId);

  if (!m) {
    return (
      <Screen>
        <Header title="Memory" onBack={navigation.goBack} />
        <Empty text="This memory was removed." />
      </Screen>
    );
  }

  const persona = personas.find((p) => p.persona_id === m.persona_id);

  const confirmRevoke = () =>
    Alert.alert('Delete this memory?', 'It will vanish from every persona.', [
      { text: 'Cancel', style: 'cancel' },
      {
        text: 'Delete',
        style: 'destructive',
        onPress: async () => {
          await revokeMemory(m.memory_id);
          navigation.goBack();
        },
      },
    ]);

  return (
    <Screen scroll>
      <Header title="Memory detail" onBack={navigation.goBack} />
      <Title>{m.title || 'Untitled memory'}</Title>
      <Caption style={{ marginBottom: 16 }}>
        {SOURCE_LABEL[m.source_type]} · {dateLabel(m.created_at)}
      </Caption>

      <Card>
        <Caption>Used by</Caption>
        <Body>{persona ? `${persona.display_name} (AI)` : 'Unknown persona'}</Body>
      </Card>
      <Card>
        <Caption>Consent</Caption>
        <Body>
          {m.approved_at ? `Approved on ${dateLabel(m.approved_at)}. Revoke any time.` : 'Not approved yet.'}
        </Body>
      </Card>
      {!!m.persona_response && (
        <Card>
          <Caption>Content</Caption>
          <Body>{m.persona_response}</Body>
        </Card>
      )}

      <Button title="Delete memory" variant="secondary" onPress={confirmRevoke} style={{ marginTop: 8 }} />
    </Screen>
  );
}