import React, { useMemo } from 'react';
import { View, Text, Pressable, TextInput, ScrollView, Switch, StyleSheet } from 'react-native';
import { useTheme } from '../context/ThemeContext';
import { R } from '../theme';

// Returns the active colors plus styles built from them.
function useUi() {
    const { colors } = useTheme();
    const s = useMemo(() => makeStyles(colors), [colors]);
    return { c: colors, s };
}

export function Screen({ children, scroll = false, style }) {
    const { s } = useUi();
    if (scroll) {
        return (
            <ScrollView style={s.bg} contentContainerStyle={[s.pad, style]} keyboardShouldPersistTaps="handled">
                {children}
            </ScrollView>
        );
    }
    return <View style={[s.bg, s.pad, style]}>{children}</View>;
}

export function Header({ title, onBack, right = null }) {
    const { c, s } = useUi();
    return (
        <View style={s.header}>
            {onBack ? (
                <Pressable onPress={onBack} hitSlop={12} style={{ minWidth: 60 }}>
                    <Text style={s.back}>‹ Back</Text>
                </Pressable>
            ) : (
                <View style={{ minWidth: 60 }} />
            )}
            <Text style={s.headerTitle} numberOfLines={1}>{title}</Text>
            <View style={{ minWidth: 60, alignItems: 'flex-end' }}>{right}</View>
        </View>
    );
}

export function Title({ children, style }) {
    const { s } = useUi();
    return <Text style={[s.title, style]}>{children}</Text>;
}

export function Body({ children, style }) {
    const { s } = useUi();
    return <Text style={[s.body, style]}>{children}</Text>;
}

export function Caption({ children, style }) {
    const { s } = useUi();
    return <Text style={[s.caption, style]}>{children}</Text>;
}

export function Button({ title, onPress, variant = 'primary', disabled = false, style }) {
    const { c, s } = useUi();

    const palette = {
        primary: { bg: c.primary, fg: c.onPrimary, border: c.primary },
        secondary: { bg: c.surface, fg: c.text, border: c.border },
        ghost: { bg: 'transparent', fg: c.text, border: 'transparent' },
    }[variant];

    return (
        <Pressable
            disabled={disabled}
            onPress={onPress}
            style={({ pressed }) => [
                s.btn,
                {
                    backgroundColor: palette.bg,
                    borderColor: palette.border,
                    opacity: disabled ? 0.4 : pressed ? 0.85 : 1,
                },
                style,
            ]}
        >
            <Text style={[s.btnText, { color: palette.fg }]}>{title}</Text>
        </Pressable>
    );
}

export function Chip({ label, selected, onPress }) {
    const { c, s } = useUi();
    return (
        <Pressable
            onPress={onPress}
            style={[s.chip, selected && { backgroundColor: c.primary, borderColor: c.primary }]}
        >
            <Text style={{ color: selected ? c.onPrimary : c.text, fontSize: 13, fontWeight: '500' }}>{label}</Text>
        </Pressable>
    );
}

export function Field({ label, style, ...props }) {
    const { c, s } = useUi();
    return (
        <View style={[{ marginBottom: 16 }, style]}>
            {!!label && <Caption style={{ marginBottom: 6 }}>{label}</Caption>}
            <TextInput placeholderTextColor={c.textMuted} style={s.input} {...props} />
        </View>
    );
}

export function Row({ title, subtitle, value, onValueChange, onPress, disabled }) {
    const { c, s } = useUi();
    const hasSwitch = value !== undefined;
    const Wrap = onPress && !hasSwitch ? Pressable : View;
    return (
        <Wrap onPress={onPress} style={s.row}>
            <View style={{ flex: 1, paddingRight: 12 }}>
                <Text style={s.rowTitle}>{title}</Text>
                {!!subtitle && <Caption>{subtitle}</Caption>}
            </View>
            {hasSwitch ? (
                <Switch
                    value={!!value}
                    onValueChange={onValueChange ?? (() => { })}
                    disabled={disabled || !onValueChange}
                    trackColor={{ true: c.primary, false: c.border }}
                    thumbColor={c.text}
                />
            ) : onPress ? (
                <Text style={{ color: c.textMuted, fontSize: 18 }}>›</Text>
            ) : null}
        </Wrap>
    );
}

export function Card({ children, onPress, style }) {
    const { s } = useUi();
    const Comp = onPress ? Pressable : View;
    return <Comp onPress={onPress} style={[s.card, style]}>{children}</Comp>;
}

export function Level({ label, value, onChange }) {
    const { c } = useUi();
    return (
        <View style={{ marginBottom: 18 }}>
            <View style={{ flexDirection: 'row', justifyContent: 'space-between' }}>
                <Caption>{label}</Caption>
                <Caption>{value}%</Caption>
            </View>
            <View style={{ flexDirection: 'row', gap: 6, marginTop: 8 }}>
                {[0, 1, 2, 3, 4].map((i) => (
                    <Pressable
                        key={i}
                        onPress={() => onChange((i + 1) * 20)}
                        style={{
                            flex: 1,
                            height: 10,
                            borderRadius: 5,
                            backgroundColor: value >= i * 20 + 10 ? c.primary : c.border,
                        }}
                    />
                ))}
            </View>
        </View>
    );
}

export function Stat({ label, value }) {
    const { s } = useUi();
    return (
        <View style={s.stat}>
            <Text style={s.statValue}>{value}</Text>
            <Caption>{label}</Caption>
        </View>
    );
}

export function Avatar({ letter }) {
    const { s } = useUi();
    return (
        <View style={s.avatar}>
            <Text style={s.avatarText}>{letter}</Text>
        </View>
    );
}

export function Empty({ text, children = null }) {
    const { s } = useUi();
    return (
        <View style={s.empty}>
            <Caption style={{ textAlign: 'center' }}>{text}</Caption>
            {children}
        </View>
    );
}

const makeStyles = (c) =>
    StyleSheet.create({
        bg: { flex: 1, backgroundColor: c.background },
        pad: { padding: 24, paddingTop: 16 },
        header: {
            flexDirection: 'row',
            alignItems: 'center',
            justifyContent: 'space-between',
            paddingHorizontal: 16,
            paddingTop: 56,
            paddingBottom: 12,
        },
        headerTitle: { color: c.text, fontSize: 16, fontWeight: '600', flex: 1, textAlign: 'center' },
        back: { color: c.primary, fontSize: 15 },
        title: { color: c.text, fontSize: 26, fontWeight: '700', marginBottom: 8 },
        body: { color: c.text, fontSize: 14, lineHeight: 20 },
        caption: { color: c.textMuted, fontSize: 12, lineHeight: 16 },
        btn: {
            height: 52,
            borderRadius: R.button,
            borderWidth: 1,
            alignItems: 'center',
            justifyContent: 'center',
            paddingHorizontal: 20,
        },
        btnText: { fontSize: 15, fontWeight: '600' },
        chip: {
            paddingVertical: 8,
            paddingHorizontal: 14,
            borderRadius: 20,
            borderWidth: 1,
            borderColor: c.border,
            marginRight: 8,
            marginBottom: 8,
        },
        input: {
            backgroundColor: c.surface,
            borderRadius: R.input,
            borderWidth: 1,
            borderColor: c.border,
            color: c.text,
            paddingHorizontal: 14,
            paddingVertical: 12,
            fontSize: 15,
        },
        row: {
            flexDirection: 'row',
            alignItems: 'center',
            backgroundColor: c.surface,
            borderRadius: R.card,
            padding: 16,
            marginBottom: 10,
            borderWidth: 1,
            borderColor: c.border,
        },
        rowTitle: { color: c.text, fontSize: 15, fontWeight: '500' },
        card: {
            backgroundColor: c.surface,
            borderRadius: R.card,
            borderWidth: 1,
            borderColor: c.border,
            padding: 16,
            marginBottom: 12,
        },
        stat: {
            flex: 1,
            backgroundColor: c.surface,
            borderRadius: R.card,
            borderWidth: 1,
            borderColor: c.border,
            padding: 16,
        },
        statValue: { color: c.text, fontSize: 26, fontWeight: '700' },
        avatar: {
            width: 40,
            height: 40,
            borderRadius: 20,
            backgroundColor: c.primary,
            alignItems: 'center',
            justifyContent: 'center',
        },
        avatarText: { color: c.onPrimary, fontWeight: '700', fontSize: 16 },
        empty: { alignItems: 'center', padding: 32 },
    });