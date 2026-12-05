import React from 'react';
import { View, Text, Pressable } from 'react-native';
import { useRouter } from 'expo-router';
import { Screen } from '@/components/Screen';
import { Wordmark } from '@/components/Wordmark';
import { Icon } from '@/components/Icon';
import { Orb } from '@/components/Orb';
import { Stat } from '@/components/Stat';
import { Row } from '@/components/Row';
import { BottomNav } from '@/components/BottomNav';
import { useTheme } from '@/contexts/ThemeContext';
import { useApp } from '@/contexts/AppContext';
import { s } from '@/lib/scale';

export default function Profile() {
  const router = useRouter();
  const { theme } = useTheme();
  const { user, personas, memories } = useApp();
  const name = user?.name?.trim() || '—';
  const email = user?.email?.trim() || '—';
  const initial = (name && name !== '—' ? name[0] : '?').toUpperCase();
  return (
    <Screen blobs={[{ x: -130, y: -60, size: 300 }, { x: 230, y: 560, size: 280 }]} style={{ paddingBottom: s(100) }}>
      <View style={{ flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' }}>
        <Wordmark />
        <Pressable onPress={() => router.push('/settings')} style={{ width: s(38), height: s(38), borderRadius: s(19), backgroundColor: theme.card, borderWidth: 1, borderColor: theme.stroke, alignItems: 'center', justifyContent: 'center' }}><Icon name="pen" size={s(16)} color={theme.text} /></Pressable>
      </View>
      <View style={{ alignItems: 'center', marginTop: s(18) }}>
        <View style={{ width: s(84), height: s(84), borderRadius: s(42), overflow: 'hidden', alignItems: 'center', justifyContent: 'center', backgroundColor: theme.card }}><Text style={{ color: theme.text, fontSize: s(34), fontFamily: 'DMSans_500Medium' }}>{initial}</Text></View>
        <Text style={{ color: theme.text, fontSize: s(19), fontFamily: 'DMSans_500Medium', marginTop: s(12) }}>{name}</Text>
        <Text style={{ color: theme.sub, fontSize: s(12), fontFamily: 'DMSans_400Regular', marginTop: s(2) }}>{email}</Text>
      </View>
      <View style={{ flexDirection: 'row', gap: s(10), marginTop: s(18), marginBottom: s(14) }}>
        <Stat value={memories.length} label="Memories" /><Stat value={personas.length} label="Personas" /><Stat value={0} label="Shared" />
      </View>
      <Row icon="user" title="Edit profile" subtitle="Name, photo" right="chevron" onPress={() => router.push('/settings')} />
      <Row icon="users" title="My personas" subtitle="Manage and pause" right="chevron" onPress={() => router.push('/(tabs)/personas')} />
      <Row icon="history" title="Consent history" subtitle="Every yes and no" right="chevron" onPress={() => router.push('/privacy')} />
      <Row icon="card" title="Subscription" subtitle="Free plan" right="chevron" />
      <Row icon="shield" title="Privacy and data" subtitle="Controls and export" right="chevron" onPress={() => router.push('/privacy')} />
      <Row icon="globe" title="Settings" subtitle="App preferences" right="chevron" onPress={() => router.push('/settings')} />
      <BottomNav active="Profile" />
    </Screen>
  );
}
