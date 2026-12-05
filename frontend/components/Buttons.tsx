import React from 'react';
import { View, Text, Pressable, ViewStyle } from 'react-native';
import { LinearGradient } from 'expo-linear-gradient';
import { ArrowRight } from 'lucide-react-native';
import { useTheme } from '@/contexts/ThemeContext';
import { s } from '@/lib/scale';

export function Button({ title, onPress, style }: { title: string; onPress?: () => void; style?: ViewStyle }) {
  const { theme } = useTheme();
  const inner = (
    <View style={{ height: s(56), borderRadius: s(28), paddingLeft: s(22), paddingRight: s(7), flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' }}>
      <Text style={{ color: theme.primaryText, fontSize: s(15), fontFamily: 'DMSans_600SemiBold' }}>{title}</Text>
      <View style={{ width: s(42), height: s(42), borderRadius: s(21), overflow: 'hidden' }}>
        {Array.isArray(theme.primaryKnobBg) ? (
          <LinearGradient colors={theme.primaryKnobBg} start={{ x: 0.5, y: 0 }} end={{ x: 0.5, y: 1 }} style={{ flex: 1, alignItems: 'center', justifyContent: 'center' }}>
            <ArrowRight size={s(18)} color={theme.primaryKnobIcon} strokeWidth={2} />
          </LinearGradient>
        ) : (
          <View style={{ flex: 1, backgroundColor: theme.primaryKnobBg, alignItems: 'center', justifyContent: 'center' }}>
            <ArrowRight size={s(18)} color={theme.primaryKnobIcon} strokeWidth={2} />
          </View>
        )}
      </View>
    </View>
  );
  const wrapStyle = [{ borderRadius: s(28), ...theme.primaryShadow }, style] as any;
  if (Array.isArray(theme.primaryBg)) {
    return <Pressable onPress={onPress} style={wrapStyle}><LinearGradient colors={theme.primaryBg} start={{ x: 0, y: 0.5 }} end={{ x: 1, y: 0.5 }} style={{ borderRadius: s(28) }}>{inner}</LinearGradient></Pressable>;
  }
  return <Pressable onPress={onPress} style={[wrapStyle, { backgroundColor: theme.primaryBg }]}>{inner}</Pressable>;
}

export function GhostButton({ title, icon, onPress, style, textColor, borderColor }: { title: string; icon?: React.ReactNode; onPress?: () => void; style?: ViewStyle; textColor?: string; borderColor?: string }) {
  const { theme } = useTheme();
  return (
    <Pressable onPress={onPress} style={[{ height: s(52), borderRadius: s(26), backgroundColor: theme.ghostBg, borderWidth: 1, borderColor: borderColor || theme.stroke, alignItems: 'center', justifyContent: 'center', flexDirection: 'row', gap: s(8) }, style]}>
      {icon}
      <Text style={{ color: textColor || theme.text, fontSize: s(14), fontFamily: 'DMSans_500Medium' }}>{title}</Text>
    </Pressable>
  );
}
