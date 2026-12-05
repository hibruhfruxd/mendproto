import React from 'react';
import { View, Text } from 'react-native';
import { useLocalSearchParams, useRouter } from 'expo-router';
import { Screen } from '@/components/Screen';
import { BackPill } from '@/components/NavBits';
import { Card, Chip } from '@/components/Card';
import { Icon } from '@/components/Icon';
import { Orb } from '@/components/Orb';
import { LabelCaps } from '@/components/Type';
import { Button, GhostButton } from '@/components/Buttons';
import { BottomArea } from '@/components/BottomNav';
import { useTheme } from '@/contexts/ThemeContext';
import { useApp } from '@/contexts/AppContext';
import { s } from '@/lib/scale';

export default function MemoryDetail() {
  const { id } = useLocalSearchParams<{ id: string }>();
  const router = useRouter();
  const { theme } = useTheme();
  const { memories, live } = useApp();
  const mem: any = memories.find((m: any) => m.id === id);
  return (
    <Screen blobs={[{ x: 230, y: -20, size: 260 }, { x: -130, y: 660, size: 300 }]}>
      <View style={{ flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' }}><BackPill /><Text style={{ color: theme.sub, fontSize: s(12), fontFamily: 'DMSans_400Regular' }}></Text></View>
      <Card style={{ marginTop: s(14), height: s(210), overflow: 'hidden', alignItems: 'center', justifyContent: 'center' }}>
        <View style={{ width: s(54), height: s(54), borderRadius: s(27), backgroundColor: theme.card2, alignItems: 'center', justifyContent: 'center' }}><Icon name="image" size={s(22)} color={theme.text} /></View>
      </Card>
      {!live && !mem ? <Text style={{ color: theme.sub, marginTop: s(18) }}>Sign in to view memories from the server.</Text> : null}
      {mem ? (
        <>
          <Text style={{ color: theme.text, fontSize: s(26), fontFamily: 'DMSans_500Medium', marginTop: s(18) }}>{mem.title || 'Memory'}</Text>
          <Text style={{ color: theme.sub, fontSize: s(13), fontFamily: 'DMSans_400Regular', marginTop: s(4) }}>{mem.subtitle || ''}</Text>
          {mem.approvedAt ? <Text style={{ color: theme.sub, fontSize: s(12), marginTop: s(8) }}>Approved: {String(mem.approvedAt)}</Text> : null}
          {mem.details ? <Text style={{ color: theme.text, fontSize: s(14), marginTop: s(12) }}>{mem.details}</Text> : null}
        </>
      ) : live ? (
        <Text style={{ color: theme.sub, marginTop: s(18) }}>Memory not found.</Text>
      ) : null}
      <BottomArea>
        <GhostButton title="Back" onPress={() => router.back()} />
      </BottomArea>
    </Screen>
  );
}
