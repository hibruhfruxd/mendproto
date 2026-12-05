import React from 'react';
import { View } from 'react-native';
import { useRouter } from 'expo-router';
import { Screen } from '@/components/Screen';
import { BackPill, ProgressSegments } from '@/components/NavBits';
import { Heading } from '@/components/Type';
import { Chip } from '@/components/Card';
import { SliderRow } from '@/components/SliderRow';
import { Field } from '@/components/Field';
import { Button } from '@/components/Buttons';
import { BottomArea } from '@/components/BottomNav';
import { usePersonaDraft } from '@/contexts/PersonaDraftContext';
import { s } from '@/lib/scale';

export default function PersonaPersonality() {
  const router = useRouter();
  const { draft, setDraft } = usePersonaDraft();
  const toggle = (t: string) => setDraft({ tone: draft.tone.includes(t) ? draft.tone.filter(x=>x!==t) : [...draft.tone, t] });
  return (
    <Screen blobs={[{ x: 250, y: -60, size: 260 }, { x: -130, y: 600, size: 320 }]}>
      <BackPill right="2 / 4" />
      <ProgressSegments total={4} filled={2} />
      <View style={{ marginTop: s(22) }}><Heading title="Voice and personality" /></View>
      <View style={{ flexDirection: 'row', flexWrap: 'wrap', marginTop: s(20) }}>
        {['Warm','Funny','Calm','Direct','Poetic'].map(t => <Chip key={t} label={t} on={draft.tone.includes(t)} onPress={()=>toggle(t)} />)}
      </View>
      <View style={{ marginTop: s(8) }}>
        <SliderRow label="Formality" value={draft.formality} onChange={v => setDraft({ formality: v })} />
        <SliderRow label="Humour" value={draft.humour} onChange={v => setDraft({ humour: v })} />
        <SliderRow label="Memory depth" value={draft.memoryDepth} onChange={v => setDraft({ memoryDepth: v })} />
      </View>
      <View style={{ marginTop: s(10) }}><Field icon="chat" label="Favourite phrases" value={draft.phrases} onChangeText={v => setDraft({ phrases: v })} /></View>
      <BottomArea><Button title="Next" onPress={() => router.push('/persona/boundaries')} /></BottomArea>
    </Screen>
  );
}
