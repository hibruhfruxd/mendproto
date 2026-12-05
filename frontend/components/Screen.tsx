import React from 'react';
import { View, StyleSheet, ViewStyle } from 'react-native';
import { LinearGradient } from 'expo-linear-gradient';
import { SafeAreaView } from 'react-native-safe-area-context';
import { useTheme } from '@/contexts/ThemeContext';
import { s } from '@/lib/scale';
import { Blob, StatusBarRow } from './ScreenBits';

export function Screen({ children, blobs = [], style }: { children: React.ReactNode; blobs?: { x: number; y: number; size: number }[]; style?: ViewStyle }) {
  const { theme } = useTheme();
  const content = (
    <View style={{ flex: 1 }}>
      {blobs.map((b, i) => <Blob key={i} {...b} />)}
      <StatusBarRow />
      <View style={[{ flex: 1, paddingHorizontal: s(20), paddingTop: s(52) }, style]}>{children}</View>
    </View>
  );
  if (theme.bgGradient) {
    return <LinearGradient colors={theme.bgGradient} start={{ x: 0.2, y: 0 }} end={{ x: 0.8, y: 1 }} style={{ flex: 1 }}>{content}</LinearGradient>;
  }
  return <View style={{ flex: 1, backgroundColor: theme.bg }}>{content}</View>;
}
