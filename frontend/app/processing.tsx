import React, { useEffect, useState } from 'react';
import { View, Text } from 'react-native';
import Svg, { Circle } from 'react-native-svg';
import { useLocalSearchParams, useRouter } from 'expo-router';
import { Screen } from '@/components/Screen';
import { BackPill, ProgressSegments } from '@/components/NavBits';
import { Heading } from '@/components/Type';
import { Card } from '@/components/Card';
import { Row } from '@/components/Row';
import { GhostButton } from '@/components/Buttons';
import { BottomArea } from '@/components/BottomNav';
import { useTheme } from '@/contexts/ThemeContext';
import { useApp } from '@/contexts/AppContext';
import { s } from '@/lib/scale';

function Ring({ pct }: { pct: number }) {
  const { theme, name } = useTheme();
  const size = s(168); const r = s(72); const c = 2 * Math.PI * r; const stroke = s(10);
  return (
    <View style={{ alignItems: 'center', marginTop: s(24) }}>
      <View style={{ width: size, height: size, alignItems: 'center', justifyContent: 'center' }}>
        <Svg width={size} height={size} style={{ position: 'absolute' }}>
          <Circle cx={size/2} cy={size/2} r={r} stroke={theme.track} strokeWidth={stroke} fill="none" />
          <Circle cx={size/2} cy={size/2} r={r} stroke="#FF7A1A" strokeWidth={stroke} fill="none" strokeDasharray={`${c}`} strokeDashoffset={c * (1 - pct/100)} strokeLinecap="round" rotation="-90" origin={`${size/2}, ${size/2}`} />
        </Svg>
        <View style={{ width: s(134), height: s(134), borderRadius: s(67), backgroundColor: name === 'dark' ? '#0A0A0A' : '#FBF5EE', borderWidth: 1, borderColor: theme.stroke, alignItems: 'center', justifyContent: 'center' }}>
          <Text style={{ color: theme.text, fontSize: s(32), fontFamily: 'DMSans_500Medium' }}>{pct}%</Text>
          <Text style={{ color: theme.sub, fontSize: s(11), fontFamily: 'DMSans_400Regular' }}>scanning</Text>
        </View>
      </View>
    </View>
  );
}
function Bar({ label, pct }: { label: string; pct: number }) {
  const { theme } = useTheme();
  return (<View style={{ marginBottom: s(10) }}><View style={{ flexDirection: 'row', justifyContent: 'space-between' }}><Text style={{ color: theme.text, fontSize: s(12), fontFamily: 'DMSans_400Regular' }}>{label}</Text><Text style={{ color: theme.accent, fontSize: s(12), fontFamily: 'DMSans_600SemiBold' }}>{pct}%</Text></View><View style={{ height: s(5), borderRadius: s(3), backgroundColor: theme.track, marginTop: s(6), overflow: 'hidden' }}><View style={{ width: `${pct}%`, height: '100%', backgroundColor: '#FF7A1A' }} /></View></View>);
}

export default function Processing() {
  const router = useRouter();
  const params = useLocalSearchParams<any>();
  const { theme } = useTheme();
  const { uploadAndReview, personas, live } = useApp();
  const [pct, setPct] = useState(0);
  const [err, setErr] = useState<string | null>(null);
  useEffect(() => {
    let mounted = true;
    const run = async () => {
      try {
        const file = params.uri ? { uri: params.uri, name: params.name, mimeType: params.mimeType } : null;
        const cands = await uploadAndReview(params.personaId || personas[0]?.id || 'p1', file, params.sourceType || 'letter_note', (p)=> { if (mounted) setPct(p); });
        if (!mounted) return;
        router.replace({ pathname: '/review', params: { candidates: JSON.stringify(cands || []), sourceType: params.sourceType || '' } });
      } catch (e: any) {
        if (!mounted) return;
        setErr(e?.message || 'Upload or transcription failed. You can retry.');
        setPct(0);
      }
    }; run(); return () => { mounted = false; };
  }, []);
  const p2 = Math.round(pct * 0.55); const p3 = Math.round(pct * 0.2);
  return (
    <Screen blobs={[{ x: 250, y: -60, size: 260 }, { x: -130, y: 620, size: 320 }]}>
      <BackPill right="2 / 4" /><ProgressSegments total={4} filled={2} />
      <View style={{ marginTop: s(22) }}><Heading title="Reading your upload" sub="Most processing happens on your device. You can pause any time." /></View>
      <Ring pct={pct} />
      {err ? <Card style={{ marginTop: s(16), padding: s(14) }}><Text style={{ color: '#FF7A1A' }}>{err}</Text><Text onPress={() => router.back()} style={{ marginTop: s(8), color: '#FF7A1A', textDecorationLine: 'underline' }}>Go back and retry</Text></Card> : null}
      <Card style={{ marginTop: s(22), paddingHorizontal: s(16), paddingTop: s(6), paddingBottom: s(14) }}>
        <Bar label={params.sourceType === 'audio' ? 'Uploading audio' : 'Scanning upload'} pct={pct} /><Bar label="Transcribing / extracting" pct={p2} /><Bar label="Preparing review" pct={p3} />
      </Card>
      <View style={{ marginTop: s(12) }}><Row icon="shield" title="On-device first" subtitle="Raw files are kept server-side until you manage them; this flow only saves what you approve." iconColor="#FF7A1A" /></View>
      {!live ? <Text style={{ marginTop: s(8), color: theme.sub, fontSize: s(11) }}>Not connected to backend (mock flow).</Text> : null}
      <BottomArea>{err ? null : <GhostButton title="Cancel" onPress={() => router.back()} />}</BottomArea>
    </Screen>
  );
}
