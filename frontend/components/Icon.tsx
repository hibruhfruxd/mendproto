import React from 'react';
import { View, Text } from 'react-native';
import * as L from 'lucide-react-native';
import { s } from '@/lib/scale';

const map: Record<string, any> = {
  user: L.User, mail: L.Mail, lock: L.Lock, eye: L.Eye, check: L.Check, shield: L.Shield, store: L.Database,
  mic: L.Mic, users: L.Users, spark: L.Sparkles, image: L.Image, chat: L.MessageSquare, file: L.FileText, pen: L.Pencil,
  plus: L.Plus, home: L.Home, grid: L.LayoutGrid, bell: L.Bell, search: L.Search, download: L.Download, clock: L.Clock,
  globe: L.Globe, help: L.HelpCircle, face: L.ScanFace, trash: L.Trash2, ban: L.Ban, send: L.Send, back: L.ChevronLeft,
  chev: L.ChevronRight, arrow: L.ArrowRight, card: L.CreditCard, history: L.History, backspace: L.Delete,
};

export function Icon({ name, size = 18, color = '#fff' }: { name: string; size?: number; color?: string }) {
  const C = map[name] || L.Circle;
  return <C size={size} color={color} strokeWidth={1.8} />;
}

export function StatCard({ value, label }: { value: string | number; label: string }) {
  return (
    <View style={{ flex: 1, paddingVertical: s(12), alignItems: 'center' }}>
      <Text style={{ fontSize: s(22), fontFamily: 'DMSans_500Medium' }}>{value}</Text>
      <Text style={{ fontSize: s(10), marginTop: s(2) }}>{label}</Text>
    </View>
  );
}
