import React from 'react';
import { View, Text, TextInput, Pressable } from 'react-native';
import { useTheme } from '@/contexts/ThemeContext';
import { s } from '@/lib/scale';
import { Card } from './Card';
import { Icon } from './Icon';

export function Field({ icon, label, value, onChangeText, right, secure, placeholder }: { icon: string; label: string; value: string; onChangeText?: (t: string) => void; right?: React.ReactNode; secure?: boolean; placeholder?: string }) {
  const { theme } = useTheme();
  return (
    <Card style={{ height: s(62), paddingHorizontal: s(14), flexDirection: 'row', alignItems: 'center', gap: s(12), marginBottom: s(10) }}>
      <View style={{ width: s(36), height: s(36), borderRadius: s(18), backgroundColor: theme.iconBg, alignItems: 'center', justifyContent: 'center' }}>
        <Icon name={icon} size={s(17)} color={theme.text} />
      </View>
      <View style={{ flex: 1 }}>
        <Text style={{ color: theme.sub, fontSize: s(10), fontFamily: 'DMSans_400Regular' }}>{label}</Text>
        <TextInput value={value} onChangeText={onChangeText} placeholder={placeholder} placeholderTextColor={theme.sub} secureTextEntry={secure} style={{ color: theme.text, fontSize: s(14), fontFamily: 'DMSans_500Medium', padding: 0, margin: 0 }} />
      </View>
      {right}
    </Card>
  );
}
