import React, { useState } from 'react';
import { View, Text } from 'react-native';
import { useRouter } from 'expo-router';
import { Screen } from '@/components/Screen';
import { BackPill } from '@/components/NavBits';
import { Heading } from '@/components/Type';
import { OtpBox, Numpad } from '@/components/OtpNumpad';
import { Button } from '@/components/Buttons';
import { BottomArea } from '@/components/BottomNav';
import { useTheme } from '@/contexts/ThemeContext';
import { s } from '@/lib/scale';

export default function Verify() {
  const router = useRouter();
  const { theme } = useTheme();
  const [digits, setDigits] = useState(['4','8','2','','','']);
  const onKey = (k: string) => {
    setDigits(prev => {
      const next = [...prev];
      if (k === 'back') { const i = [...next].reverse().findIndex(d=>d); const idx = i === -1 ? 0 : 5 - i; next[idx] = ''; return next; }
      const idx = next.findIndex(d => !d); if (idx === -1) return next; next[idx] = k; return next;
    });
  };
  const active = digits.findIndex(d => !d);
  return (
    <Screen blobs={[{ x: 240, y: -80, size: 280 }, { x: -120, y: 600, size: 320 }]}>
      <BackPill right="Step 2" />
      <View style={{ marginTop: s(18) }}>
        <Heading title="Check your email" />
        <Text style={{ color: theme.sub, fontSize: s(13), fontFamily: 'DMSans_400Regular', lineHeight: s(19), marginTop: s(8) }}>We sent a 6-digit code to <Text style={{ color: theme.text, fontFamily: 'DMSans_500Medium' }}>ana@email.com</Text>.</Text>
      </View>
      <View style={{ flexDirection: 'row', justifyContent: 'space-between', marginTop: s(28) }}>
        {digits.map((d,i) => <OtpBox key={i} char={d} active={i === active} />)}
      </View>
      <View style={{ marginTop: s(22) }}><Button title="Verify" onPress={() => router.push('/consent')} /></View>
      <Text style={{ textAlign: 'center', color: theme.sub, fontSize: s(11), fontFamily: 'DMSans_400Regular', marginTop: s(14) }}>Resend code in <Text style={{ color: theme.text, fontFamily: 'DMSans_600SemiBold' }}>0:42</Text></Text>
      <BottomArea><Numpad onKey={onKey} /></BottomArea>
    </Screen>
  );
}
