import React from 'react';
import { View, Text, Pressable } from 'react-native';
import { usePathname, useRouter } from 'expo-router';
import { LinearGradient } from 'expo-linear-gradient';
import { useTheme } from '@/contexts/ThemeContext';
import { s } from '@/lib/scale';
import { Icon } from './Icon';

const tabs = [
  { key: '/home', label: 'Home', icon: 'home' },
  { key: '/memories', label: 'Memories', icon: 'grid' },
  { key: '/personas', label: 'Personas', icon: 'users' },
  { key: '/profile', label: 'Profile', icon: 'user' },
];

export function BottomNav({ active }: { active: 'Home' | 'Memories' | 'Personas' | 'Profile' }) {
  const { theme } = useTheme();
  const router = useRouter();
  return (
    <View style={{ position: 'absolute', left: s(16), right: s(16), bottom: s(24), height: s(62), borderRadius: s(31), backgroundColor: theme.navBg, borderWidth: 1, borderColor: theme.stroke, flexDirection: 'row', alignItems: 'center', justifyContent: 'space-around' }}>
      {tabs.map(t => {
        const on = t.label === active;
        const content = (
          <View style={{ width: s(66), height: s(48), borderRadius: s(24), alignItems: 'center', justifyContent: 'center', gap: s(2) }}>
            <Icon name={t.icon} size={s(18)} color={on ? theme.navActiveText : theme.sub} />
            <Text style={{ fontSize: s(9), color: on ? theme.navActiveText : theme.sub, fontFamily: 'DMSans_500Medium' }}>{t.label}</Text>
          </View>
        );
        return (
          <Pressable key={t.key} onPress={() => router.replace(`/(tabs)${t.key}` as any)}>
            {on && Array.isArray(theme.navActiveBg) ? <LinearGradient colors={theme.navActiveBg} start={{x:0,y:0.5}} end={{x:1,y:0.5}} style={{ borderRadius: s(24) }}>{content}</LinearGradient>
              : on ? <View style={{ backgroundColor: theme.navActiveBg as string, borderRadius: s(24) }}>{content}</View> : content}
          </Pressable>
        );
      })}
    </View>
  );
}

export function BottomArea({ children }: { children: React.ReactNode }) {
  return <View style={{ position: 'absolute', left: s(20), right: s(20), bottom: s(34), gap: s(10) }}>{children}</View>;
}
