import React from 'react';
import { View, Text, Pressable, StyleSheet } from 'react-native';
import { useTheme } from '../context/ThemeContext';

const OPTIONS = [
    { key: 'system', label: 'System', hint: 'Follows your phone' },
    { key: 'light', label: 'Light' },
    { key: 'dark', label: 'Dark' },
];

export default function ThemeSettings() {
    const { preference, setPreference, colors, spacing, radii } = useTheme();

    return (
        <View style={{ gap: spacing.sm }}>
            <Text style={[styles.title, { color: colors.textMuted }]}>THEME</Text>

            {OPTIONS.map((opt) => {
                const selected = preference === opt.key;
                return (
                    <Pressable
                        key={opt.key}
                        accessibilityRole="radio"
                        accessibilityState={{ checked: selected }}
                        onPress={() => setPreference(opt.key)}
                        style={({ pressed }) => [
                            styles.row,
                            {
                                backgroundColor: colors.surface,
                                borderColor: selected ? colors.primary : colors.border,
                                borderRadius: radii.md,
                                padding: spacing.md,
                                opacity: pressed ? 0.85 : 1,
                            },
                        ]}
                    >
                        <View style={{ flex: 1 }}>
                            <Text style={[styles.label, { color: colors.text }]}>{opt.label}</Text>
                            {opt.hint ? (
                                <Text style={[styles.hint, { color: colors.textMuted }]}>{opt.hint}</Text>
                            ) : null}
                        </View>

                        <View style={[styles.radio, { borderColor: selected ? colors.primary : colors.textMuted }]}>
                            {selected ? <View style={[styles.dot, { backgroundColor: colors.primary }]} /> : null}
                        </View>
                    </Pressable>
                );
            })}
        </View>
    );
}

const styles = StyleSheet.create({
    title: { fontSize: 12, letterSpacing: 1, marginBottom: 4 },
    row: { flexDirection: 'row', alignItems: 'center', borderWidth: 1 },
    label: { fontSize: 16, fontWeight: '500' },
    hint: { fontSize: 12, marginTop: 2 },
    radio: {
        width: 20,
        height: 20,
        borderRadius: 10,
        borderWidth: 2,
        alignItems: 'center',
        justifyContent: 'center',
    },
    dot: { width: 10, height: 10, borderRadius: 5 },
});