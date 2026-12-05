import React from 'react';
import { View, Text } from 'react-native';
import { useRouter } from 'expo-router';
import { LinearGradient } from 'expo-linear-gradient';
import { Screen } from '@/components/Screen';
import { Logo } from '@/components/Logo';
import { Orb } from '@/components/Orb';
import { Button, GhostButton } from '@/components/Buttons';
import { BottomArea } from '@/components/BottomNav';
import { s } from '@/lib/scale';

export default function Splash() {
  const router = useRouter();
  return (
    <Screen blobs={[{ x: -120, y: 560, size: 420 }, { x: 240, y: -100, size: 300 }]}>
      <View style={{ position: 'absolute', right: s(40), top: s(120), width: s(64), height: s(64), borderRadius: s(32), overflow: 'hidden', shadowColor: '#000', shadowOffset: { width: 0, height: 8 }, shadowOpacity: 0.25, shadowRadius: 20, elevation: 6 }}>
        <LinearGradient colors={['#FFFFFF', '#ECE6E0', '#C9C0B8']} locations={[0, 0.55, 1]} start={{ x: 0.35, y: 0.3 }} end={{ x: 0.8, y: 0.9 }} style={{ flex: 1 }} />
      </View>
      <View style={{ position: 'absolute', left: s(35), top: s(215), width: s(320), height: s(320), alignItems: 'center', justifyContent: 'center' }}>
        <Orb size={320} />
        <View style={{ position: 'absolute', alignItems: 'center' }}>
          <Logo width={s(130)} dot="#1A0C00" curve="#1A0C00" />
          <Text style={{ marginTop: s(10), fontSize: s(46), fontFamily: 'DMSans_500Medium', letterSpacing: -1.5, color: '#FFFFFF' }}>mendly</Text>
          <Text style={{ marginTop: s(4), fontSize: s(12), fontFamily: 'DMSans_400Regular', color: 'rgba(255,255,255,.75)' }}>A safe space for what's still unsaid.</Text>
        </View>
      </View>
      <BottomArea>
        <Button title="Get started" onPress={() => router.push('/promise')} />
        <GhostButton title="I already have an account" onPress={() => router.push('/login')} style={{ height: s(54), borderRadius: s(27) }} />
      </BottomArea>
    </Screen>
  );
}
