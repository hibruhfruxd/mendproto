import React, { useMemo } from 'react';
import { View, Text, Pressable, ScrollView, StyleSheet } from 'react-native';
import { useTheme } from '../context/ThemeContext';
import ThemeSettings from '../components/ThemeSettings';

const ROWS = [
    { key: 'notifications', label: 'Notifications', hint: 'Gentle reminders' },
    { key: 'faceid', label: 'Face ID lock', hint: 'Open with biometrics' },
    { key: 'language', label: 'Language', hint: 'English' },
    { key: 'help', label: 'Help center', hint: 'FAQ and support' },
];

export function SettingsScreen() {
    const { colors, spacing, radii } = useTheme();
    const styles = useMemo(() => makeStyles(colors, spacing, radii), [colors, spacing, radii]);

    return (
        <ScrollView style={styles.container} contentContainerStyle={styles.content}>
            <Text style={styles.heading}>Settings</Text>

            <ThemeSettings />

            <View style={styles.section}>
                {ROWS.map((row) => (
                    <Pressable
                        key={row.key}
                        style={({ pressed }) => [styles.row, { opacity: pressed ? 0.85 : 1 }]}
                    >
                        <View style={{ flex: 1 }}>
                            <Text style={styles.rowLabel}>{row.label}</Text>
                            <Text style={styles.rowHint}>{row.hint}</Text>
                        </View>
                        <Text style={styles.chevron}>›</Text>
                    </Pressable>
                ))}
            </View>

            <Pressable style={styles.logout}>
                <Text style={styles.logoutText}>Log out</Text>
            </Pressable>

            <Pressable style={styles.deleteButton}>
                <Text style={styles.deleteText}>Delete account and all data</Text>
            </Pressable>
            <Text style={styles.deleteNote}>Deletion is permanent and removes all personas.</Text>
        </ScrollView>
    );
}

const makeStyles = (c, spacing, radii) =>
    StyleSheet.create({
        container: { flex: 1, backgroundColor: c.background },
        content: { padding: spacing.lg, gap: spacing.md },
        heading: { fontSize: 24, fontWeight: '700', color: c.text, marginBottom: spacing.sm },
        section: { gap: spacing.sm },
        row: {
            flexDirection: 'row',
            alignItems: 'center',
            backgroundColor: c.surface,
            borderColor: c.border,
            borderWidth: 1,
            borderRadius: radii.md,
            padding: spacing.md,
        },
        rowLabel: { fontSize: 16, fontWeight: '500', color: c.text },
        rowHint: { fontSize: 12, color: c.textMuted, marginTop: 2 },
        chevron: { fontSize: 22, color: c.textMuted, marginLeft: spacing.sm },
        logout: {
            alignItems: 'center',
            padding: spacing.md,
            borderRadius: radii.md,
            backgroundColor: c.surfaceAlt,
        },
        logoutText: { color: c.text, fontSize: 16, fontWeight: '600' },
        deleteButton: { alignItems: 'center', padding: spacing.md },
        deleteText: { color: c.danger, fontSize: 15, fontWeight: '600' },
        deleteNote: { color: c.textMuted, fontSize: 12, textAlign: 'center' },
    });