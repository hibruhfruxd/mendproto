import React, { createContext, useContext, useMemo, useState, useEffect } from 'react';
import { useColorScheme } from 'react-native';
import AsyncStorage from '@react-native-async-storage/async-storage';
import { dark, light, Theme, ThemeName } from '@/constants/tokens';

type ThemeCtx = {
  theme: Theme;
  name: ThemeName;
  manual: ThemeName | 'system';
  setManual: (v: ThemeName | 'system') => void;
  toggle: () => void;
};

const Ctx = createContext<ThemeCtx | null>(null);
const KEY = 'mendly.theme';

export function ThemeProvider({ children }: { children: React.ReactNode }) {
  const system = useColorScheme();
  const [manual, setManualState] = useState<ThemeName | 'system'>('system');
  useEffect(() => { AsyncStorage.getItem(KEY).then(v => { if (v === 'dark' || v === 'light' || v === 'system') setManualState(v); }); }, []);
  const setManual = (v: ThemeName | 'system') => { setManualState(v); AsyncStorage.setItem(KEY, v).catch(() => {}); };
  const name: ThemeName = manual === 'system' ? (system === 'light' ? 'light' : 'dark') : manual;
  const theme = name === 'dark' ? dark : light;
  const value = useMemo(() => ({ theme, name, manual, setManual, toggle: () => setManual(name === 'dark' ? 'light' : 'dark') }), [theme, name, manual]);
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export const useTheme = () => {
  const v = useContext(Ctx);
  if (!v) throw new Error('useTheme outside ThemeProvider');
  return v;
};
