import React from 'react';
import { View, Text, Pressable } from 'react-native';
import { ChevronRight } from 'lucide-react-native';
import { useTheme } from '@/contexts/ThemeContext';
import { s } from '@/lib/scale';
import { Card } from './Card';
import { Toggle } from './Toggle';
import { Icon } from './Icon';

export function Row({ icon, title, subtitle, right, onPress, toggle, locked, iconColor }: { icon: string; title: string; subtitle?: string; right?: 'none' | 'chevron'; onPress?: () => void; toggle?: { value: boolean; onChange: (v: boolean) => void; locked?: boolean }; locked?: boolean; iconColor?: string }) {
  const { theme } = useTheme();
  return (
    <Card onPress={toggle ? undefined : onPress} style={{ flexDirection: 'row', alignItems: 'center', gap: s(12), paddingVertical: s(11), paddingHorizontal: s(14), minHeight: s(60), marginBottom: s(10) }}>
      <View style={{ width: s(36), height: s(36), borderRadius: s(18), backgroundColor: theme.iconBg, alignItems: 'center', justifyContent: 'center' }}>
        <Icon name={icon} size={s(17)} color={iconColor || theme.text} />
      </View>
      <View style={{ flex: 1 }}>
        <Text style={{ color: theme.text, fontSize: s(14), fontFamily: 'DMSans_500Medium' }}>{title}</Text>
        {subtitle ? <Text style={{ color: theme.sub, fontSize: s(11), fontFamily: 'DMSans_400Regular', marginTop: s(2) }}>{subtitle}</Text> : null}
      </View>
      {toggle ? <Toggle value={toggle.value} onChange={toggle.onChange} locked={toggle.locked} /> : right === 'chevron' ? <ChevronRight size={s(16)} color={theme.sub} /> : null}
    </Card>
  );
}
