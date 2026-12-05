import React from 'react';
import { View, Text, StyleSheet } from 'react-native';
import Svg, { Circle, Defs, RadialGradient, Stop } from 'react-native-svg';
import { useTheme } from '@/contexts/ThemeContext';
import { s } from '@/lib/scale';

export function Blob({ x, y, size }: { x: number; y: number; size: number }) {
  const { theme } = useTheme();
  const S = s(size);
  return (
    <View style={[StyleSheet.absoluteFill, { pointerEvents: 'none' }]} >
      <Svg width={S} height={S} style={{ position: 'absolute', left: s(x), top: s(y), opacity: theme.blobOpacity }}>
        <Defs>
          <RadialGradient id="g" cx="50%" cy="50%" r="50%">
            <Stop offset="0%" stopColor="#FF7A1A" stopOpacity="1" />
            <Stop offset="45%" stopColor="#FF6A00" stopOpacity="0.55" />
            <Stop offset="72%" stopColor="#FF6A00" stopOpacity="0" />
          </RadialGradient>
        </Defs>
        <Circle cx={S / 2} cy={S / 2} r={S / 2} fill="url(#g)" />
      </Svg>
    </View>
  );
}

export function StatusBarRow() {
  const { theme } = useTheme();
  return (
    <View style={{ position: 'absolute', top: s(14), left: s(26), right: s(26), flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center', zIndex: 20 }}>
      <Text style={{ color: theme.text, fontSize: s(13), fontWeight: '600', fontFamily: 'DMSans_600SemiBold' }}>9:41</Text>
      <View style={{ flexDirection: 'row', alignItems: 'center', gap: s(4) }}>
        <Text style={{ color: theme.text, fontSize: s(12), fontWeight: '600', fontFamily: 'DMSans_600SemiBold' }}>5G</Text>
        <View style={{ width: s(22), height: s(11), borderRadius: 2, borderWidth: 1, borderColor: theme.text, padding: 1 }}>
          <View style={{ flex: 1, backgroundColor: theme.text, borderRadius: 1 }} />
        </View>
      </View>
    </View>
  );
}
