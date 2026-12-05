import React from 'react';
import { View, Text, Pressable } from 'react-native';
import { useTheme } from '@/contexts/ThemeContext';
import { s } from '@/lib/scale';

export function Toggle({ value, onChange, locked }: { value: boolean; onChange?: (v: boolean) => void; locked?: boolean }) {
  const { theme } = useTheme();
  return (
    <Pressable onPress={() => !locked && onChange?.(!value)} style={{ width: s(44), height: s(26), borderRadius: s(13), backgroundColor: value ? '#FF7A1A' : theme.track, padding: s(3), opacity: locked ? 0.85 : 1 }}>
      <View style={{ width: s(20), height: s(20), borderRadius: s(10), backgroundColor: '#FFFFFF', marginLeft: value ? s(18) : 0, shadowColor: '#000', shadowOffset: { width: 0, height: 1 }, shadowOpacity: 0.3, shadowRadius: 3, elevation: 2 }} />
    </Pressable>
  );
}
