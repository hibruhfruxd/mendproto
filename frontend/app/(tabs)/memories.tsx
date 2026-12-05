import React, { useState } from 'react';
import { View, Text, ScrollView, Pressable } from 'react-native';
import { useRouter } from 'expo-router';
import { LinearGradient } from 'expo-linear-gradient';
import { Screen } from '@/components/Screen';
import { Wordmark } from '@/components/Wordmark';
import { Icon } from '@/components/Icon';
import { Card, Chip } from '@/components/Card';
import { BottomNav } from '@/components/BottomNav';
import { Heading } from '@/components/Type';
import { useTheme } from '@/contexts/ThemeContext';
import { useApp } from '@/contexts/AppContext';
import { s } from '@/lib/scale';

export default function Memories() {
  const router = useRouter();
  const { theme } = useTheme();
  const { memories, live } = useApp();
  const [filter, setFilter] = useState('All');
  const filtered = memories.filter((m: any) => {
    if (filter === 'All') return true;
    const t = (m.type || '').toLowerCase();
    if (filter === 'Photos') return t === 'photo' || t === 'image';
    if (filter === 'Voice') return t === 'voice' || t === 'audio';
    if (filter === 'Notes') return t === 'note' || t === 'doc' || t === 'chat' || t === 'text';
    return true;
  });
  return (
    <Screen blobs={[{ x: 230, y: 40, size: 260 }, { x: -130, y: 560, size: 300 }]} style={{ paddingBottom: s(100) }}>
      <View style={{ flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' }}>
        <Wordmark />
        <Pressable onPress={() => router.push('/add-source')} style={{ width: s(38), height: s(38), borderRadius: s(19), backgroundColor: theme.card, borderWidth: 1, borderColor: theme.stroke, alignItems: 'center', justifyContent: 'center' }}><Icon name="plus" size={s(18)} color={theme.text} /></Pressable>
      </View>
      <View style={{ marginTop: s(22) }}><Heading title="Memories" /></View>
      <View style={{ flexDirection: 'row', flexWrap: 'wrap', marginTop: s(14) }}>
        {['All', 'Photos', 'Voice', 'Notes'].map(f => <Chip key={f} label={f} on={filter === f} onPress={() => setFilter(f)} />)}
      </View>
      <ScrollView style={{ marginTop: s(4) }} contentContainerStyle={{ paddingBottom: s(100) }}>
        {!live ? <Text style={{ color: theme.sub, fontSize: s(12), marginBottom: s(10) }}>Not connected to backend. Sign in to load memories.</Text> : null}
        {filtered.length === 0 ? (
          <Text style={{ color: theme.sub, fontSize: s(13), marginTop: s(8) }}>No memories yet.</Text>
        ) : filtered.map((m: any) => (
          <Card key={m.id} onPress={() => router.push(`/memory/${m.id}`)} style={{ flexDirection: 'row', alignItems: 'center', gap: s(12), padding: s(12), marginBottom: s(10) }}>
            <LinearGradient colors={['#FFB27A', '#FF6A00']} start={{ x: 0.3, y: 0.3 }} end={{ x: 0.8, y: 0.9 }} style={{ width: s(48), height: s(48), borderRadius: s(14) }} />
            <View style={{ flex: 1 }}><Text style={{ color: theme.text, fontSize: s(14), fontFamily: 'DMSans_500Medium' }}>{m.title || 'Memory'}</Text><Text style={{ color: theme.sub, fontSize: s(11), fontFamily: 'DMSans_400Regular', marginTop: s(2) }}>{m.subtitle || ''}</Text></View>
            <Icon name="chev" size={s(16)} color={theme.sub} />
          </Card>
        ))}
      </ScrollView>
      <BottomNav active="Memories" />
    </Screen>
  );
}
