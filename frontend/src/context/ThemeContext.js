import React, { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react';
import { useColorScheme } from 'react-native';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { getTheme } from '../theme';

const STORAGE_KEY = 'mendly.themePreference';
const VALID = ['system', 'light', 'dark'];

const ThemeContext = createContext(null);

export function ThemeProvider({ children }) {
    // Falls back to dark, your current default, if the OS reports nothing.
    const systemScheme = useColorScheme();
    const [preference, setPreferenceState] = useState('system');

    useEffect(() => {
        AsyncStorage.getItem(STORAGE_KEY)
            .then((saved) => {
                if (VALID.includes(saved)) setPreferenceState(saved);
            })
            .catch(() => { });
    }, []);

    const setPreference = useCallback(async (next) => {
        setPreferenceState(next);
        try {
            await AsyncStorage.setItem(STORAGE_KEY, next);
        } catch { }
    }, []);

    const mode =
        preference === 'system'
            ? systemScheme === 'light' ? 'light' : 'dark'
            : preference;

    const value = useMemo(() => {
        const { colors, spacing, radii } = getTheme(mode);
        return { preference, mode, setPreference, colors, spacing, radii };
    }, [preference, mode, setPreference]);

    return <ThemeContext.Provider value={value}>{children}</ThemeContext.Provider>;
}

export function useTheme() {
    const ctx = useContext(ThemeContext);
    if (!ctx) throw new Error('useTheme must be used inside <ThemeProvider>');
    return ctx;
}