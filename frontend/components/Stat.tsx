import React from 'react';
import { View, Text } from 'react-native';
import { useTheme } from '@/contexts/ThemeContext';
import { s } from '@/lib/scale';
import { Card } from './Card';

export function Stat({ value, label }: { value: string | number; label: string }) {
  const { theme } = useTheme();
  return (
    <Card style={{ flex: 1, paddingVertical: s(12), alignItems: 'center' }}>
      <Text style={{ color: theme.text, fontSize: s(22), fontFamily: 'DMSans_500Medium' }}>{value}</Text>
      <Text style={{ color: theme.sub, fontSize: s(10), fontFamily: 'DMSans_400Regular', marginTop: s(2) }}>{label}</Text>
    </Card>
  );
}
