import React from 'react';
import { View, Text, Pressable } from 'react-native';
import { LinearGradient } from 'expo-linear-gradient';
import { useTheme } from '@/contexts/ThemeContext';
import { s } from '@/lib/scale';
import { Card } from './Card';

export function SliderRow({ label, value, onChange }: { label: string; value: number; onChange: (v: number) => void }) {
  const { theme } = useTheme();
  const [w, setW] = React.useState(1);
  const setFromX = (x: number) => onChange(Math.max(0, Math.min(100, Math.round((x / w) * 100))));
  return (
    <Card style={{ paddingVertical: s(12), paddingHorizontal: s(14), marginTop: s(10) }}>
      <View style={{ flexDirection: 'row', justifyContent: 'space-between' }}>
        <Text style={{ color: theme.text, fontSize: s(12), fontFamily: 'DMSans_400Regular' }}>{label}</Text>
        <Text style={{ color: theme.accent, fontSize: s(12), fontFamily: 'DMSans_600SemiBold' }}>{value}%</Text>
      </View>
      <View style={{ marginTop: s(12), height: s(20), justifyContent: 'center' }} onLayout={e => setW(e.nativeEvent.layout.width)}
        onStartShouldSetResponder={() => true} onMoveShouldSetResponder={() => true}
        onResponderGrant={e => setFromX(e.nativeEvent.locationX)} onResponderMove={e => setFromX(e.nativeEvent.locationX)}>
        <View style={{ height: s(5), borderRadius: s(3), backgroundColor: theme.track, overflow: 'hidden' }}>
          <LinearGradient colors={['#FF9448', '#FF6A00']} start={{ x: 0, y: 0.5 }} end={{ x: 1, y: 0.5 }} style={{ width: `${value}%`, height: '100%' }} />
        </View>
        <View style={{ position: 'absolute', left: `${value}%`, marginLeft: -s(8), width: s(16), height: s(16), borderRadius: s(8), backgroundColor: '#FFFFFF', shadowColor: '#000', shadowOffset: { width: 0, height: 1 }, shadowOpacity: 0.25, shadowRadius: 3, elevation: 2 }} />
      </View>
    </Card>
  );
}
