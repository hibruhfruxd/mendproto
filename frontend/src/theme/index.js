import { dark, light } from './palette';

export const palettes = { dark, light };

export const spacing = { xs: 4, sm: 8, md: 16, lg: 24, xl: 32 };
export const radii = { sm: 8, md: 14, lg: 22, pill: 999 };

// Corner radii used by ui.js. Match these to your original R values.
export const R = { button: 14, input: 12, card: 18 };

export function getTheme(mode) {
  return {
    mode,
    colors: palettes[mode] ?? dark,
    spacing,
    radii,
  };
}

// Legacy export for any file still using C. Delete once nothing imports it.
export const C = {
  midnight: dark.background,
  panel: dark.surface,
  cream: dark.text,
  line: dark.border,
  terracotta: dark.primary,
  mist: dark.textMuted,
};