import React from 'react';
import { View, Text } from 'react-native';
import { Screen } from '@/components/Screen';
import { Wordmark } from '@/components/Wordmark';
import { Heading } from '@/components/Type';
import { Row } from '@/components/Row';
import { Card } from '@/components/Card';
import { Icon } from '@/components/Icon';
import { Orb } from '@/components/Orb';
import { BottomNav } from '@/components/BottomNav';
import { useTheme } from '@/contexts/ThemeContext';
import { s } from '@/lib/scale';

export default function Privacy() {
  const { theme } = useTheme();
  return (
    <Screen blobs={[{ x: -130, y: -60, size: 300 }, { x: 230, y: 560, size: 280 }]} style={{ paddingBottom: s(100) }}>
      <View style={{ marginTop: s(8) }}><Wordmark /></View>
      <View style={{ marginTop: s(22) }}><Heading title="Privacy and data" /></View>
      <View style={{ marginTop: s(20) }}>
        <Row icon="eye" title="Who can see personas" subtitle="Only me" right="chevron" />
        <Row icon="download" title="Download my data" subtitle="Zip of everything" right="chevron" />
        <Row icon="clock" title="Auto-delete memories" subtitle="After 2 years" right="chevron" />
      </View>
      <Card style={{ marginTop: s(14), padding: s(18), height: s(130), overflow: 'hidden' }}>
        <View style={{ position: 'absolute', right: -s(30), top: -s(20) }}><Orb size={140} shadow={false} /></View>
        <Icon name="shield" size={s(22)} color={theme.accent} />
        <Text style={{ color: theme.text, fontSize: s(19), fontFamily: 'DMSans_500Medium', marginTop: s(10) }}>Your data, your call</Text>
        <Text style={{ color: theme.sub, fontSize: s(11), fontFamily: 'DMSans_400Regular', marginTop: s(4), width: s(190) }}>Revoke consent and the memory vanishes from every persona.</Text>
      </Card>
      <BottomNav active="Profile" />
    </Screen>
  );
}
