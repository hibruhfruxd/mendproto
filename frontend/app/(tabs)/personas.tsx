import React from 'react';
import { View, Text } from 'react-native';
import { useRouter } from 'expo-router';
import { Screen } from '@/components/Screen';
import { Wordmark } from '@/components/Wordmark';
import { Card } from '@/components/Card';
import { BottomNav } from '@/components/BottomNav';
import { Orb } from '@/components/Orb';
import { Heading } from '@/components/Type';
import { Button } from '@/components/Buttons';
import { useTheme } from '@/contexts/ThemeContext';
import { useApp } from '@/contexts/AppContext';
import { s } from '@/lib/scale';

export default function PersonasTab() {
  const router = useRouter();
  const { theme } = useTheme();
  const { personas, live } = useApp();
  const list = personas || [];
  return (
    <Screen blobs={[{ x: 220, y: 40, size: 260 }, { x: -130, y: 560, size: 300 }]} style={{ paddingBottom: s(100) }}>
      <Wordmark />
      <View style={{ marginTop: s(22) }}><Heading title="Personas" sub="AI personas built from your approved memories." /></View>
      {!live ? <Text style={{ color: theme.sub, fontSize: s(12), marginTop: s(8) }}>Sign in to load personas.</Text> : null}
      {list.length === 0 && live ? <Text style={{ color: theme.sub, fontSize: s(13), marginTop: s(12) }}>No personas yet.</Text> : null}
      {list.map((p: any, i: number) => (
        <Card key={p.id || i} style={{ marginTop: i === 0 ? s(20) : s(10), padding: s(16) }} onPress={() => router.push({ pathname: '/chat', params: { personaId: p.id } })}>
          <View style={{ flexDirection: 'row', alignItems: 'center', gap: s(12) }}>
            <View style={{ width: s(44), height: s(44), borderRadius: s(22), overflow: 'hidden', alignItems: 'center', justifyContent: 'center' }}><Orb size={44} shadow={false} /><Text style={{ position: 'absolute', color: '#1A0C00', fontFamily: 'DMSans_700Bold' }}>{(p.name || 'P')[0]}</Text></View>
            <View style={{ flex: 1 }}><Text style={{ color: theme.text, fontSize: s(15), fontFamily: 'DMSans_500Medium' }}>{p.name}</Text><Text style={{ color: theme.sub, fontSize: s(11), fontFamily: 'DMSans_400Regular' }}>{p.relationship || ''}</Text></View>
          </View>
        </Card>
      ))}
      <View style={{ marginTop: s(20) }}><Button title="Create a persona" onPress={() => router.push('/persona/identity')} /></View>
      <BottomNav active="Personas" />
    </Screen>
  );
}
