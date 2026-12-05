import React from 'react';
import { View, Text } from 'react-native';
import { useRouter } from 'expo-router';
import { Screen } from '@/components/Screen';
import { Wordmark } from '@/components/Wordmark';
import { Icon } from '@/components/Icon';
import { Stat } from '@/components/Stat';
import { Row } from '@/components/Row';
import { BottomNav } from '@/components/BottomNav';
import { useTheme } from '@/contexts/ThemeContext';
import { useApp } from '@/contexts/AppContext';
import { s } from '@/lib/scale';

export default function Home() {
  const router = useRouter();
  const { theme } = useTheme();
  const { user, personas, memories } = useApp();
  const displayName = user?.name?.trim() || 'there';
  return (
    <Screen blobs={[{ x: 210, y: 70, size: 240 }, { x: -130, y: 520, size: 280 }]} style={{ paddingBottom: s(100) }}>
      <View style={{ marginTop: s(8), flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' }}>
        <Wordmark />
        <View style={{ width: s(38), height: s(38), borderRadius: s(19), backgroundColor: theme.card, borderWidth: 1, borderColor: theme.stroke, alignItems: 'center', justifyContent: 'center' }}><Icon name="bell" size={s(18)} color={theme.text} /></View>
      </View>
      <Text style={{ color: theme.text, fontSize: s(34), fontFamily: 'DMSans_500Medium', marginTop: s(22) }}>Hi, {displayName}</Text>
      <View style={{ flexDirection: 'row', gap: s(10), marginTop: s(18) }}>
        <Stat value={memories.length} label="Memories" /><Stat value={personas.length} label="Personas" /><Stat value="—" label="" />
      </View>
      <View style={{ marginTop: s(14) }}>
        <Row icon="plus" title="Add a memory" subtitle="Text, photo or voice" right="chevron" onPress={() => router.push('/add-source')} />
        <Row icon="spark" title="Create a persona" subtitle="Turn memories into a voice" right="chevron" onPress={() => router.push('/persona/identity')} />
        {personas[0] ? (
          <Row icon="chat" title={`Talk to ${personas[0].name}`} subtitle="Open chat" right="chevron" onPress={() => router.push('/chat')} />
        ) : (
          <Row icon="chat" title="Talk" subtitle="Create a persona first" right="chevron" onPress={() => router.push('/persona/identity')} />
        )}
      </View>
      <BottomNav active="Home" />
    </Screen>
  );
}
