import React, { useState } from 'react';
import { View, Text, Pressable } from 'react-native';
import { useRouter } from 'expo-router';
import { Screen } from '@/components/Screen';
import { BackPill } from '@/components/NavBits';
import { Heading } from '@/components/Type';
import { Field } from '@/components/Field';
import { Button, GhostButton } from '@/components/Buttons';
import { BottomArea } from '@/components/BottomNav';
import { Icon } from '@/components/Icon';
import { useTheme } from '@/contexts/ThemeContext';
import { useApp } from '@/contexts/AppContext';
import { s } from '@/lib/scale';

export default function Login() {
  const router = useRouter();
  const { theme } = useTheme();
  const { logIn } = useApp();
  const [email, setEmail] = useState('ana@email.com');
  const [pw, setPw] = useState('password');
  const [show, setShow] = useState(false);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const submit = async () => { try { setBusy(true); setErr(null); await logIn(email, pw); router.replace('/(tabs)/home'); } catch (e:any) { setErr(e?.message || 'Login failed.'); } finally { setBusy(false); } };
  return (
    <Screen blobs={[{ x: 240, y: -80, size: 280 }, { x: -120, y: 620, size: 320 }]}>
      <BackPill />
      <View style={{ marginTop: s(26) }}><Heading title="Welcome back" sub="Your memories are right where you left them." /></View>
      <View style={{ marginTop: s(26) }}>
        <Field icon="mail" label="Email" value={email} onChangeText={setEmail} />
        <Field icon="lock" label="Password" value={pw} onChangeText={setPw} secure={!show} right={
          <View style={{ flexDirection: 'row', alignItems: 'center', gap: s(8) }}>
            <Pressable onPress={() => setShow(v=>!v)}><Icon name="eye" size={s(18)} color={theme.sub} /></Pressable>
            <View style={{ height: s(28), borderRadius: s(14), backgroundColor: theme.card2, paddingHorizontal: s(10), justifyContent: 'center' }}>
              <Text style={{ color: theme.text, fontSize: s(11), fontFamily: 'DMSans_400Regular' }}>Forgot password?</Text>
            </View>
          </View>
        } />
      </View>
      <BottomArea>
        {err ? <Text style={{ color: '#FF7A1A', textAlign: 'center', fontSize: s(12) }}>{err}</Text> : null}
        <Button title={busy ? 'Logging in...' : 'Log in'} onPress={submit} />
        <GhostButton title="Use Face ID" icon={<Icon name="face" size={s(18)} color={theme.text} />} onPress={submit} />
        <Text style={{ textAlign: 'center', color: theme.sub, fontSize: s(12), fontFamily: 'DMSans_400Regular' }}>New here? <Text onPress={() => router.push('/signup')} style={{ textDecorationLine: 'underline', color: theme.text }}>Create account</Text></Text>
      </BottomArea>
    </Screen>
  );
}
