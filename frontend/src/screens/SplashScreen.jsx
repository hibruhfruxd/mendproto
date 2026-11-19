import React from 'react';
import { View, Text, Pressable } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { useTheme } from '../context/ThemeContext';
import { useResponsive } from '../theme/responsive';
import AppLogo from '../components/AppLogo';

export function SplashScreen({ navigation }) {
    const { colors } = useTheme();
    const insets = useSafeAreaInsets();
    const { s, font } = useResponsive();

    return (
        <View
            style={{
                flex: 1,
                backgroundColor: colors.background,
                paddingHorizontal: s(24),
                paddingBottom: Math.max(insets.bottom, s(16)) + s(8),
            }}
        >
            <View style={{ flex: 1, alignItems: 'center', justifyContent: 'center' }}>
                <AppLogo size={s(130)} rounded={0.26} />
                <Text style={{ marginTop: s(24), fontSize: font(42), fontWeight: '800', color: colors.text, letterSpacing: -1 }}>
                    Mendaly
                </Text>
                <Text style={{ marginTop: s(8), fontSize: font(14), color: colors.textMuted, textAlign: 'center' }}>
                    A safe space for what's still unsaid.
                </Text>
            </View>

            <Pressable
                onPress={() => navigation.navigate('Onboarding')}
                style={{ height: s(54), borderRadius: 16, backgroundColor: colors.primary, alignItems: 'center', justifyContent: 'center' }}
            >
                <Text style={{ fontSize: font(16), fontWeight: '700', color: colors.onPrimary }}>Get started</Text>
            </Pressable>

            <Pressable
                onPress={() => navigation.navigate('Login')}
                style={{ marginTop: s(12), height: s(54), borderRadius: 16, borderWidth: 1, borderColor: colors.border, alignItems: 'center', justifyContent: 'center' }}
            >
                <Text style={{ fontSize: font(15), fontWeight: '600', color: colors.text }}>I already have an account</Text>
            </Pressable>
        </View>
    );
}