import React from 'react';
import { View, Text } from 'react-native';
import { useRouter } from 'expo-router';
import { Screen } from '@/components/Screen';
import { BackPill, ProgressSegments } from '@/components/NavBits';
import { Logo } from '@/components/Logo';
import { Heading } from '@/components/Type';
import { Row } from '@/components/Row';
import { Button } from '@/components/Buttons';
import { BottomArea } from '@/components/BottomNav';
import { useTheme } from '@/contexts/ThemeContext';
import { s } from '@/lib/scale';

export default function PromiseScreen() {
  const router = useRouter();
  const { theme } = useTheme();
  return (
    <Screen blobs={[{ x: 240, y: -60, size: 260 }, { x: -100, y: 640, size: 300 }]}>
      <BackPill right="1 / 3" />
      <ProgressSegments total={3} filled={1} />
      <View style={{ marginTop: s(22) }}><Logo width={s(46)} dot={theme.text} curve={theme.accent} /></View>
      <View style={{ marginTop: s(14) }}>
        <Text style={{ color: theme.text, fontSize: s(32), fontFamily: 'DMSans_500Medium', letterSpacing: -0.6, lineHeight: s(36) }}>Nothing is saved without your yes.</Text>
        <Text style={{ color: theme.sub, fontSize: s(14), fontFamily: 'DMSans_400Regular', lineHeight: s(20), marginTop: s(8) }}>mendly turns the memories you choose into gentle AI personas. You decide what goes in, who sees it and when it is deleted.</Text>
      </View>
      <View style={{ marginTop: s(26) }}>
        <Row icon="check" title="Consent first" subtitle="Every memory needs your approval." />
        <Row icon="lock" title="Private by default" subtitle="Personas stay in your account unless you share them." />
      </View>
      <BottomArea><Button title="Continue" onPress={() => router.push('/signup')} /></BottomArea>
    </Screen>
  );
}
