import React from 'react';
import { View } from 'react-native';
import { LinearGradient } from 'expo-linear-gradient';
import { s } from '@/lib/scale';

export function Orb({ size, style, shadow = true }: { size: number; style?: any; shadow?: boolean }) {
  const S = s(size);
  return (
    <View style={[{ width: S, height: S, borderRadius: S / 2, ...(shadow ? { shadowColor: '#FF6A00', shadowOffset: { width: 0, height: 20 }, shadowOpacity: 0.35, shadowRadius: 60, elevation: 12 } : {}) }, style]}>
      <LinearGradient
        colors={['#FFA863', '#FF7A1A', '#FF6200']}
        locations={[0, 0.55, 1]}
        start={{ x: 0.35, y: 0.3 }}
        end={{ x: 0.8, y: 0.9 }}
        style={{ flex: 1, borderRadius: S / 2 }}
      />
    </View>
  );
}
