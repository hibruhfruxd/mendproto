import React, { useMemo, useState } from 'react';
import { View, Text } from 'react-native';
import { useLocalSearchParams, useRouter } from 'expo-router';
import { Screen } from '@/components/Screen';
import { BackPill, ProgressSegments } from '@/components/NavBits';
import { Heading } from '@/components/Type';
import { Card } from '@/components/Card';
import { Button } from '@/components/Buttons';
import { BottomArea } from '@/components/BottomNav';
import { useTheme } from '@/contexts/ThemeContext';
import { useApp } from '@/contexts/AppContext';
import { s } from '@/lib/scale';

export default function Review() {
  const router = useRouter(); const { theme } = useTheme(); const { approve, personas } = useApp();
  const params = useLocalSearchParams<any>();
  const candidates = useMemo(() => { try { return JSON.parse(params.candidates || '[]'); } catch { return []; } }, [params.candidates]);
  const [saving, setSaving] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const save = async () => {
    setErr(null); setSaving(true);
    try {
      const items = candidates.length ? candidates.map((c:any)=>({ memory_id: c.memory_id, title: c.title, persona_response: c.persona_response || c.__transcript || '', source_type: c.source_type || 'audio_transcript' })) : [];
      if (!items.length) { router.replace('/(tabs)/home'); return; }
      await approve(personas[0]?.id || 'p1', items);
      router.replace('/(tabs)/home');
    } catch (e: any) {
      setErr(e?.message || 'Could not save memory. Backend may be offline or consent disabled.');
    } finally { setSaving(false); }
  };
  const first = candidates[0];
  const isAudio = params.sourceType === 'audio' || (first && first.source_type === 'audio_transcript');
  return (
    <Screen blobs={[{ x: 250, y: -60, size: 260 }, { x: -130, y: 620, size: 320 }]}>
      <BackPill right="3 / 4" /><ProgressSegments total={4} filled={3} />
      <View style={{ marginTop: s(22) }}><Heading title="Review before saving" sub="Only approved content becomes a memory." /></View>
      {isAudio && first ? (
        <Card style={{ marginTop: s(18), padding: s(14) }}>
          <Text style={{ color: theme.text, fontFamily: 'DMSans_600SemiBold' }}>{first.title || 'Audio note'}</Text>
          <Text style={{ color: theme.sub, marginTop: s(4), fontSize: s(12) }}>Status: {first.__status || 'unknown'}</Text>
          {first.__error ? <Text style={{ color: '#FF7A1A', marginTop: s(6), fontSize: s(12) }}>Error: {String(first.__error)}</Text> : null}
          <Text style={{ color: theme.text, marginTop: s(10), fontSize: s(13) }}>{first.__transcript ? first.__transcript : '(No transcript yet. If status is failed, go back and retry transcription/upload.)'}</Text>
        </Card>
      ) : (
        <View style={{ marginTop: s(22) }}><Text style={{ color: theme.sub }}>No items to review from this flow.</Text></View>
      )}
      {err ? <Text style={{ color: '#FF7A1A', marginTop: s(10) }}>{err}</Text> : null}
      <BottomArea>
        <Button title={saving ? 'Saving...' : 'Save memory'} onPress={save} />
        <Text onPress={() => router.replace('/(tabs)/home')} style={{ textAlign: 'center', color: theme.sub, fontSize: s(12), fontFamily: 'DMSans_400Regular', textDecorationLine: 'underline' }}>Discard</Text>
      </BottomArea>
    </Screen>
  );
}
