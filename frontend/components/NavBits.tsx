import React from 'react';
import { View, Text, Pressable } from 'react-native';
import { LinearGradient } from 'expo-linear-gradient';
import { ChevronLeft } from 'lucide-react-native';
import { useRouter } from 'expo-router';
import { useTheme } from '@/contexts/ThemeContext';
import { s } from '@/lib/scale';

export function BackPill({ right }: { right?: string }) {
  const { theme } = useTheme();
  const router = useRouter();
  return (
    <View style={{ height: s(32), marginTop: s(4), flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' }}>
      <Pressable onPress={() => router.back()} style={{ height: s(30), borderRadius: s(15), paddingLeft: s(8), paddingRight: s(12), backgroundColor: theme.ghostBg, borderWidth: 1, borderColor: theme.stroke, flexDirection: 'row', alignItems: 'center', gap: s(2) }}>
        <ChevronLeft size={s(14)} color={theme.text} strokeWidth={2} />
        <Text style={{ color: theme.text, fontSize: s(12), fontFamily: 'DMSans_500Medium' }}>Back</Text>
      </Pressable>
      {right ? <Text style={{ color: theme.sub, fontSize: s(12), fontFamily: 'DMSans_400Regular' }}>{right}</Text> : <View />}
    </View>
  );
}

export function ProgressSegments({ total, filled }: { total: number; filled: number }) {
  const { theme } = useTheme();
  return (
    <View style={{ flexDirection: 'row', gap: s(6), marginTop: s(16) }}>
      {Array.from({ length: total }).map((_, i) => (
        <View key={i} style={{ flex: 1, height: s(3), borderRadius: s(2), backgroundColor: i < filled ? '#FF7A1A' : theme.track }} />
      ))}
    </View>
  );
}
