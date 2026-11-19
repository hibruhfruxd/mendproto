import React, { useMemo } from 'react';
import { View, Text } from 'react-native';
import { useApp } from '../context/AppContext';
import { useTheme } from '../context/ThemeContext';
import { Screen, Title, Body, Caption, Card, Stat } from '../components/ui';
import { greeting, timeAgo } from '../utils';

function Action({ letter, title, sub, onPress }) {
  const { colors } = useTheme();
  const s = useMemo(() => makeActionStyles(colors), [colors]);
  return (
    <Card onPress={onPress} style={s.card}>
      <View style={s.badge}>
        <Text style={s.letter}>{letter}</Text>
      </View>
      <View style={{ flex: 1 }}>
        <Text style={s.title}>{title}</Text>
        <Caption>{sub}</Caption>
      </View>
      <Text style={s.chevron}>›</Text>
    </Card>
  );
}

export function HomeScreen({ navigation }) {
  const { user, personas, memories, resetDraft } = useApp();
  const latest = personas[0];
  const firstName = user?.full_name?.split(' ')[0] || '';

  const newPersona = () => {
    resetDraft();
    navigation.navigate('PersonaIdentity');
  };

  return (
    <Screen scroll style={{ paddingTop: 56 }}>
      <Title>
        {greeting()}, {firstName}
      </Title>

      <View style={{ flexDirection: 'row', gap: 12, marginVertical: 16 }}>
        <Stat label="Memories" value={memories.length} />
        <Stat label="Personas" value={personas.length} />
      </View>

      <Caption style={{ marginBottom: 8 }}>Continue where you left off</Caption>
      {latest ? (
        <Card onPress={() => navigation.navigate('PersonaChat', { personaId: latest.persona_id })}>
          <Body style={{ fontWeight: '600' }}>{latest.display_name}</Body>
          <Caption>
            {latest.relationship_label} ·{' '}
            {latest.last_talked_at ? `Last chat ${timeAgo(latest.last_talked_at)}` : 'Not chatted yet'}
          </Caption>
        </Card>
      ) : (
        <Card>
          <Body>No personas yet. Create one to start.</Body>
        </Card>
      )}

      <Action letter="A" title="Add a memory" sub="Text, photo or voice" onPress={() => navigation.navigate('AddMemory')} />
      <Action letter="C" title="Create a persona" sub="Turn memories into a voice" onPress={newPersona} />
      {latest && (
        <Action
          letter="T"
          title={`Talk to ${latest.display_name}`}
          sub="Chat with the AI persona"
          onPress={() => navigation.navigate('PersonaChat', { personaId: latest.persona_id })}
        />
      )}
    </Screen>
  );
}

const makeActionStyles = (c) => ({
  card: { flexDirection: 'row', alignItems: 'center' },
  badge: {
    width: 36,
    height: 36,
    borderRadius: 18,
    backgroundColor: c.border,
    alignItems: 'center',
    justifyContent: 'center',
    marginRight: 12,
  },
  letter: { color: c.primary, fontWeight: '700' },
  title: { color: c.text, fontSize: 15, fontWeight: '600' },
  chevron: { color: c.textMuted, fontSize: 18 },
});