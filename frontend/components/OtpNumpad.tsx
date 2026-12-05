import React from 'react';
import { View, Text, Pressable } from 'react-native';
import { useTheme } from '@/contexts/ThemeContext';
import { s } from '@/lib/scale';
import { Icon } from './Icon';

export function OtpBox({ char, active }: { char?: string; active?: boolean }) {
  const { theme } = useTheme();
  return (
    <View style={{ width: s(46), height: s(56), borderRadius: s(15), backgroundColor: theme.card, borderWidth: active ? 1.5 : 1, borderColor: active ? '#FF7A1A' : theme.stroke, alignItems: 'center', justifyContent: 'center' }}>
      <Text style={{ color: theme.text, fontSize: s(22), fontFamily: 'DMSans_500Medium' }}>{char || ''}</Text>
    </View>
  );
}

export function Numpad({ onKey }: { onKey: (k: string) => void }) {
  const { theme } = useTheme();
  const keys = ['1','2','3','4','5','6','7','8','9','','0','back'];
  return (
    <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: s(9) }}>
      {keys.map((k, i) => {
        if (k === '') return <View key={i} style={{ width: (s(390 - 40 - 18) / 3), height: s(50) }} />;
        return (
          <Pressable key={i} onPress={() => onKey(k)} style={{ width: (s(390 - 40 - 18) / 3), height: s(50), borderRadius: s(16), backgroundColor: theme.card, borderWidth: 1, borderColor: theme.stroke, alignItems: 'center', justifyContent: 'center' }}>
            {k === 'back' ? <Icon name="backspace" size={s(20)} color={theme.text} /> : <Text style={{ color: theme.text, fontSize: s(19), fontFamily: 'DMSans_500Medium' }}>{k}</Text>}
          </Pressable>
        );
      })}
    </View>
  );
}
