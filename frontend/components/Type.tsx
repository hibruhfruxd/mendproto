import React from 'react';
import { View, Text } from 'react-native';
import { useTheme } from '@/contexts/ThemeContext';
import { s } from '@/lib/scale';

export function Heading({ title, sub }: { title: string; sub?: string }) {
  const { theme } = useTheme();
  return (
    <View>
      <Text style={{ color: theme.text, fontSize: s(28), fontFamily: 'DMSans_500Medium', letterSpacing: -0.6, lineHeight: s(32) }}>{title}</Text>
      {sub ? <Text style={{ color: theme.sub, fontSize: s(13), fontFamily: 'DMSans_400Regular', lineHeight: s(19), marginTop: s(8) }}>{sub}</Text> : null}
    </View>
  );
}
export function LabelCaps({ children, style }: { children: React.ReactNode; style?: any }) {
  const { theme } = useTheme();
  return <Text style={[{ color: theme.sub, fontSize: s(10), letterSpacing: 1.2, fontFamily: 'DMSans_600SemiBold', marginBottom: s(8) }, style]}>{children}</Text>;
}
