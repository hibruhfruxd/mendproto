import React, { useState } from 'react';
import { View, Text } from 'react-native';
import { useRouter } from 'expo-router';
import { Screen } from '@/components/Screen';
import { BackPill, ProgressSegments } from '@/components/NavBits';
import { Heading } from '@/components/Type';
import { Row } from '@/components/Row';
import { Button } from '@/components/Buttons';
import { BottomArea } from '@/components/BottomNav';
import { useApp } from '@/contexts/AppContext';
import { s } from '@/lib/scale';

export default function Consent() {
  const router = useRouter();
  const { saveConsent } = useApp();
  const [c, setC] = useState({ storeMemories: true, voice: false, sharing: false, improve: false });
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const set = (k: keyof typeof c) => (v: boolean) => setC(p => ({ ...p, [k]: v }));
  const submit = async () => {
    try { setBusy(true); setErr(null); await saveConsent(c as any); router.replace('/(tabs)/home'); }
    catch (e: any) { setErr(e?.message || 'Could not save consent.'); }
    finally { setBusy(false); }
  };
  return (
    <Screen blobs={[{ x: 250, y: -60, size: 260 }, { x: -120, y: 640, size: 300 }]}>
      <BackPill right="1 / 3" />
      <ProgressSegments total={3} filled={1} />
      <View style={{ marginTop: s(22) }}><Heading title="Your consent settings" sub="Change these any time. Everything starts switched off except what you allow." /></View>
      <View style={{ marginTop: s(22) }}>
        <Row icon="store" title="Store memories" subtitle="Text, photos, notes" toggle={{ value: c.storeMemories, onChange: set('storeMemories') }} />
        <Row icon="mic" title="Voice recordings" subtitle="Needed for voice personas" toggle={{ value: c.voice, onChange: set('voice') }} />
        <Row icon="users" title="Persona sharing" subtitle="Let family view a persona" toggle={{ value: c.sharing, onChange: set('sharing') }} />
        <Row icon="spark" title="Improve mendly" subtitle="Share anonymous usage" toggle={{ value: c.improve, onChange: set('improve') }} />
      </View>
      <BottomArea>
        {err ? <Text style={{ color: '#FF7A1A', marginBottom: 8, textAlign: 'center' }}>{err}</Text> : null}
        <Button title={busy ? 'Saving...' : 'Save my choices'} onPress={submit} />
      </BottomArea>
    </Screen>
  );
}
