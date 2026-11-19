import React from 'react';
import { View, Text, Pressable } from 'react-native';
import { useTheme } from '../context/ThemeContext';
import { useResponsive } from '../theme/responsive';
import AppLogo from './AppLogo';

export function BrandBar() {
    const { colors } = useTheme();
    const { s, font } = useResponsive();
    return (
        <View style={{ flexDirection: 'row', alignItems: 'center', marginBottom: s(14) }}>
            <AppLogo size={s(30)} rounded={0.3} />
            <Text style={{ marginLeft: s(10), fontSize: font(20), fontWeight: '800', color: colors.text, letterSpacing: -0.5 }}>
                Mendaly
            </Text>
        </View>
    );
}

export default function ScreenHeader({ title, subtitle, brand = false, onBack }) {
    const { colors } = useTheme();
    const { s, font } = useResponsive();
    return (
        <View style={{ marginBottom: s(16) }}>
            {onBack && (
                <Pressable onPress={onBack} hitSlop={12} style={{ marginBottom: s(10) }}>
                    <Text style={{ fontSize: font(15), color: colors.primary, fontWeight: '600' }}>‹ Back</Text>
                </Pressable>
            )}
            {brand && <BrandBar />}
            {!!title && (
                <Text style={{ fontSize: font(28), fontWeight: '800', color: colors.text, letterSpacing: -0.5 }}>
                    {title}
                </Text>
            )}
            {!!subtitle && (
                <Text style={{ marginTop: s(6), fontSize: font(14), color: colors.textMuted }}>{subtitle}</Text>
            )}
        </View>
    );
}