import React, { useState } from 'react';
import { View } from 'react-native';
import { useRouter } from 'expo-router';
import { Screen } from '@/components/Screen';
import { BackPill, ProgressSegments } from '@/components/NavBits';
import { Heading, LabelCaps } from '@/components/Type';
import { Field } from '@/components/Field';
import { Chip } from '@/components/Card';
import { Button } from '@/components/Buttons';
import { BottomArea } from '@/components/BottomNav';
import { usePersonaDraft } from '@/contexts/PersonaDraftContext';
import { s } from '@/lib/scale';

export default function PersonaIdentity() {
  const router = useRouter();
  const { draft, setDraft } = usePersonaDraft();
  const rels = ['Parent', 'Friend', 'Partner', 'Mentor', 'Myself'];
  return (
    <Screen blobs={[{ x: 250, y: -60, size: 260 }, { x: -130, y: 600, size: 320 }]}>
      <BackPill right="1 / 4" />
      <ProgressSegments total={4} filled={1} />
      <View style={{ marginTop: s(22) }}><Heading title="Who is this persona?" sub="Give them a name and a reason you are creating them." /></View>
      <View style={{ marginTop: s(22) }}>
        <Field icon="user" label="Name" value={draft.name} onChangeText={v => setDraft({ name: v })} />
        <Field icon="chat" label="Why create it?" value={draft.reason} onChangeText={v => setDraft({ reason: v })} />
      </View>
      <LabelCaps style={{ marginTop: s(22) }}>RELATIONSHIP</LabelCaps>
      <View style={{ flexDirection: 'row', flexWrap: 'wrap' }}>{rels.map(r => <Chip key={r} label={r} on={draft.relationship===r} onPress={()=>setDraft({ relationship: r })} />)}</View>
      <BottomArea><Button title="Next" onPress={() => router.push('/persona/personality')} /></BottomArea>
    </Screen>
  );
}
