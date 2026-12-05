import React from 'react';
import { View, Text, Pressable, ViewStyle } from 'react-native';
import { LinearGradient } from 'expo-linear-gradient';
import { useTheme } from '@/contexts/ThemeContext';
import { s } from '@/lib/scale';

export function Card({ children, style, onPress }: { children: React.ReactNode; style?: ViewStyle; onPress?: () => void }) {
  const { theme } = useTheme();
  const Comp: any = onPress ? Pressable : View;
  return <Comp onPress={onPress} style={[{ backgroundColor: theme.card, borderWidth: 1, borderColor: theme.stroke, borderRadius: s(22), ...theme.cardShadow }, style]}>{children}</Comp>;
}

export function Chip({ label, on, onPress }: { label: string; on?: boolean; onPress?: () => void }) {
  const { theme } = useTheme();
  const content = <Text style={{ color: on ? theme.chipOnText : theme.text, fontSize: s(13), fontFamily: 'DMSans_500Medium' }}>{label}</Text>;
  const base = { height: s(34), borderRadius: s(17), paddingHorizontal: s(16), marginRight: s(6), marginBottom: s(8), borderWidth: 1, borderColor: theme.stroke, alignItems: 'center', justifyContent: 'center' } as any;
  if (on && Array.isArray(theme.chipOnBg)) return <Pressable onPress={onPress}><LinearGradient colors={theme.chipOnBg} start={{ x: 0, y: 0.5 }} end={{ x: 1, y: 0.5 }} style={[base, { borderColor: 'transparent' }]}>{content}</LinearGradient></Pressable>;
  return <Pressable onPress={onPress} style={[base, { backgroundColor: on ? (theme.chipOnBg as string) : theme.chip }]}>{content}</Pressable>;
}
