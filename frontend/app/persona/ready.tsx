import React, { useState } from 'react';
import { View, Text } from 'react-native';
import { useRouter } from 'expo-router';
import { Screen } from '@/components/Screen';
import { BackPill, ProgressSegments } from '@/components/NavBits';
import { LabelCaps } from '@/components/Type';
import { Orb } from '@/components/Orb';
import { Logo } from '@/components/Logo';
import { Card } from '@/components/Card';
import { Button, GhostButton } from '@/components/Buttons';
import { BottomArea } from '@/components/BottomNav';
import { useTheme } from '@/contexts/ThemeContext';
import { useApp } from '@/contexts/AppContext';
import { usePersonaDraft } from '@/contexts/PersonaDraftContext';
import { s } from '@/lib/scale';

export default function PersonaReady() {
  const router = useRouter();
  const { theme } = useTheme();
  const { createPersona } = useApp();
  const { draft } = usePersonaDraft();
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const start = async () => {
    try {
      setBusy(true); setErr(null);
      const created = await createPersona(draft);
      const personaId = created?.persona_id || created?.id;
      router.push(personaId ? { pathname: '/chat', params: { personaId } } : '/(tabs)/personas');
    } catch (e: any) {
      setErr(e?.message || 'Could not create persona.');
    } finally { setBusy(false); }
  };
  return (
    <Screen blobs={[{ x: -100, y: -80, size: 320 }, { x: 240, y: 600, size: 300 }]}>
      <BackPill right="4 / 4" />
      <ProgressSegments total={4} filled={4} />
      <View style={{ alignItems: 'center', marginTop: s(22) }}>
        <View style={{ width: s(230), height: s(230), alignItems: 'center', justifyContent: 'center' }}>
          <Orb size={230} />
          <View style={{ position: 'absolute' }}><Logo width={s(84)} dot="#1A0C00" curve="#1A0C00" /></View>
        </View>
      </View>
      <Text style={{ color: theme.text, fontSize: s(28), fontFamily: 'DMSans_500Medium', textAlign: 'center', marginTop: s(22), letterSpacing: -0.6 }}>Meet {draft.name} (AI)</Text>
      <View style={{ marginTop: s(20), gap: s(10) }}>
        <Card style={{ padding: s(14) }}><LabelCaps>BUILT FROM</LabelCaps><Text style={{ color: theme.text, fontSize: s(14), fontFamily: 'DMSans_400Regular' }}>12 approved memories and 3 voice clips</Text></Card>
        <Card style={{ padding: s(14) }}><LabelCaps>BOUNDARIES</LabelCaps><Text style={{ color: theme.text, fontSize: s(14), fontFamily: 'DMSans_400Regular' }}>{draft.avoidTopics.length} blocked topics, labelled AI in every chat</Text></Card>
      </View>
      <BottomArea>
        {err ? <Text style={{ color: '#FF7A1A', marginBottom: s(8), textAlign: 'center' }}>{err}</Text> : null}
        <Button title={busy ? 'Creating...' : 'Start chatting'} onPress={start} />
        <GhostButton title="Edit persona" onPress={() => router.push('/persona/identity')} />
      </BottomArea>
    </Screen>
  );
}
