import React from 'react';
import { View, ScrollView, StatusBar, Platform } from 'react-native';
import { useSafeAreaInsets } from 'react-native-safe-area-context';
import { useTheme } from '../context/ThemeContext';
import { useResponsive } from '../theme/responsive';

export default function Screen({ children, scroll = false, tabs = false, style }) {
    const { colors } = useTheme();
    const insets = useSafeAreaInsets();
    const { s, contentWidth } = useResponsive();

    const statusH = Math.max(insets.top, Platform.OS === 'android' ? StatusBar.currentHeight ?? 0 : 0);
    const inner = {
        width: '100%',
        maxWidth: contentWidth,
        alignSelf: 'center',
        paddingHorizontal: s(20),
    };
    const bottom = tabs ? s(16) : Math.max(insets.bottom, s(12)) + s(8);

    return (
        <View style={[{ flex: 1, backgroundColor: colors.background, paddingTop: statusH + s(10) }, style]}>
            {scroll ? (
                <ScrollView
                    contentContainerStyle={[inner, { paddingBottom: bottom }]}
                    keyboardShouldPersistTaps="handled"
                    showsVerticalScrollIndicator={false}
                >
                    {children}
                </ScrollView>
            ) : (
                <View style={[inner, { flex: 1, paddingBottom: bottom }]}>{children}</View>
            )}
        </View>
    );
}