import React from 'react';
import { View, Text } from 'react-native';
import { useTheme } from '@/contexts/ThemeContext';
import { s } from '@/lib/scale';
import { Logo } from './Logo';

export function Wordmark() {
  const { theme } = useTheme();
  return (
    <View style={{ flexDirection: 'row', alignItems: 'center', gap: s(8) }}>
      <Logo width={s(30)} dot={theme.text} curve={theme.accent} />
      <Text style={{ color: theme.text, fontSize: s(17), fontFamily: 'DMSans_500Medium' }}>mendly</Text>
    </View>
  );
}
