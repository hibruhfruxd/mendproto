export type ThemeName = 'dark' | 'light';

export type Theme = {
  name: ThemeName;
  bg: string;
  bgGradient?: [string, string, string];
  card: string;
  card2: string;
  stroke: string;
  text: string;
  sub: string;
  iconBg: string;
  primaryBg: [string, string] | string;
  primaryText: string;
  primaryKnobBg: [string, string] | string;
  primaryKnobIcon: string;
  track: string;
  chip: string;
  chipOnBg: [string, string] | string;
  chipOnText: string;
  navBg: string;
  navActiveBg: [string, string] | string;
  navActiveText: string;
  ghostBg: string;
  blobOpacity: number;
  cardShadow: any;
  accent: string;
  danger: string;
  primaryShadow: any;
};

export const dark: Theme = {
  name: 'dark',
  bg: '#060606',
  card: 'rgba(255,255,255,.055)',
  card2: 'rgba(255,255,255,.09)',
  stroke: 'rgba(255,255,255,.11)',
  text: '#FFFFFF',
  sub: 'rgba(255,255,255,.50)',
  iconBg: 'rgba(255,255,255,.08)',
  primaryBg: ['#FF9448', '#FF6A00'],
  primaryText: '#1A0C00',
  primaryKnobBg: '#161616',
  primaryKnobIcon: '#FFFFFF',
  track: 'rgba(255,255,255,.14)',
  chip: 'rgba(255,255,255,.06)',
  chipOnBg: ['#FF9448', '#FF6A00'],
  chipOnText: '#1A0C00',
  navBg: 'rgba(255,255,255,.07)',
  navActiveBg: ['#FF9448', '#FF6A00'],
  navActiveText: '#1A0C00',
  ghostBg: 'rgba(255,255,255,.08)',
  blobOpacity: 0.9,
  cardShadow: {},
  accent: '#FF7A1A',
  danger: '#FF7A1A',
  primaryShadow: { shadowColor: '#FF6A00', shadowOffset: { width: 0, height: 10 }, shadowOpacity: 0.25, shadowRadius: 24, elevation: 8 },
};

export const light: Theme = {
  name: 'light',
  bg: '#FBF7F2',
  bgGradient: ['#F7EDE3', '#FBF7F2', '#F6E9DC'],
  card: 'rgba(255,255,255,.72)',
  card2: 'rgba(255,255,255,.90)',
  stroke: 'rgba(255,255,255,.95)',
  text: '#171717',
  sub: 'rgba(23,23,23,.50)',
  iconBg: 'rgba(23,23,23,.06)',
  primaryBg: '#171717',
  primaryText: '#FFFFFF',
  primaryKnobBg: ['#FFA060', '#FF6A00'],
  primaryKnobIcon: '#FFFFFF',
  track: 'rgba(23,23,23,.10)',
  chip: 'rgba(255,255,255,.70)',
  chipOnBg: '#171717',
  chipOnText: '#FFFFFF',
  navBg: 'rgba(255,255,255,.80)',
  navActiveBg: '#171717',
  navActiveText: '#FFFFFF',
  ghostBg: 'rgba(255,255,255,.85)',
  blobOpacity: 0.75,
  cardShadow: { shadowColor: '#784614', shadowOffset: { width: 0, height: 6 }, shadowOpacity: 0.10, shadowRadius: 18, elevation: 4 },
  accent: '#FF7A1A',
  danger: '#FF7A1A',
  primaryShadow: { shadowColor: '#000000', shadowOffset: { width: 0, height: 10 }, shadowOpacity: 0.18, shadowRadius: 24, elevation: 8 },
};
