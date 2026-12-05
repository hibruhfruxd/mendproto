import React from 'react';
import { View, Text } from 'react-native';
import { useRouter } from 'expo-router';
import { Screen } from '@/components/Screen';
import { BackPill, ProgressSegments } from '@/components/NavBits';
import { Heading } from '@/components/Type';
import { Row } from '@/components/Row';
import { Card } from '@/components/Card';
import { Button } from '@/components/Buttons';
import { BottomArea } from '@/components/BottomNav';
import { useTheme } from '@/contexts/ThemeContext';
import { usePersonaDraft } from '@/contexts/PersonaDraftContext';
import { s } from '@/lib/scale';

export default function PersonaBoundaries() {
  const router = useRouter();
  const { theme } = useTheme();
  const { draft, setDraft } = usePersonaDraft();
  return (
    <Screen blobs={[{ x: 250, y: -60, size: 260 }, { x: -130, y: 600, size: 320 }]}>
      <BackPill right="3 / 4" />
      <ProgressSegments total={4} filled={3} />
      <View style={{ marginTop: s(22) }}><Heading title="Set boundaries" sub="You stay in control of what this persona can say." /></View>
      <View style={{ marginTop: s(20) }}>
        <Row icon="ban" title="Avoid topics" subtitle={draft.avoidTopics.join(', ')} right="chevron" />
        <Row icon="check" title="No invented facts" subtitle="Only approved memories" toggle={{ value: draft.noInventedFacts, onChange: v => setDraft({ noInventedFacts: v }) }} />
        <Row icon="shield" title="Always label as AI" subtitle="Cannot be turned off" toggle={{ value: true, onChange: () => {}, locked: true }} />
        <Row icon="clock" title="Time limit" subtitle={draft.timeLimit} right="chevron" />
      </View>
      <Card style={{ marginTop: s(10), padding: s(14) }}>
        <Text style={{ color: theme.accent, fontSize: s(13), fontFamily: 'DMSans_500Medium' }}>Consent from the person</Text>
        <Text style={{ color: theme.sub, fontSize: s(11), fontFamily: 'DMSans_400Regular', marginTop: s(4) }}>If they are living, send an invite so they can approve.</Text>
      </Card>
      <BottomArea><Button title="Next" onPress={() => router.push('/persona/ready')} /></BottomArea>
    </Screen>
  );
}
