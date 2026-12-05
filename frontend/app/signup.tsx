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

export default function SignUp() {
  const router = useRouter();
  const { theme } = useTheme();
  const { signUp } = useApp();
  const [name, setName] = useState('Ana Sharma');
  const [email, setEmail] = useState('ana@email.com');
  const [pw, setPw] = useState('password');
  const [show, setShow] = useState(false);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const submit = async () => { try { setBusy(true); setErr(null); await signUp(name, email, pw); router.push('/verify'); } catch (e:any) { setErr(e?.message || 'Signup failed.'); } finally { setBusy(false); } };
  return (
    <Screen blobs={[{ x: 240, y: -80, size: 280 }, { x: -120, y: 620, size: 320 }]}>
      <BackPill />
      <View style={{ marginTop: s(26) }}><Heading title="Create your account" sub="Start with your details. You will choose what to share later." /></View>
      <View style={{ marginTop: s(26) }}>
        <Field icon="user" label="Name" value={name} onChangeText={setName} />
        <Field icon="mail" label="Email" value={email} onChangeText={setEmail} />
        <Field icon="lock" label="Password" value={pw} onChangeText={setPw} secure={!show} right={<Pressable onPress={() => setShow(v=>!v)}><Icon name="eye" size={s(18)} color={theme.sub} /></Pressable>} />
      </View>
      <BottomArea>
        {err ? <Text style={{ color: '#FF7A1A', textAlign: 'center', fontSize: s(12) }}>{err}</Text> : null}
        <Button title={busy ? 'Creating...' : 'Create account'} onPress={submit} />
        <Text style={{ textAlign: 'center', color: theme.sub, fontSize: s(11), fontFamily: 'DMSans_400Regular' }}>or</Text>
        <GhostButton title="G Continue with Google" onPress={submit} />
      </BottomArea>
    </Screen>
  );
}
