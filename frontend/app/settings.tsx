import React from 'react';
import { View, Text } from 'react-native';
import { useRouter } from 'expo-router';
import { Screen } from '@/components/Screen';
import { Wordmark } from '@/components/Wordmark';
import { Heading } from '@/components/Type';
import { Row } from '@/components/Row';
import { GhostButton } from '@/components/Buttons';
import { BottomNav } from '@/components/BottomNav';
import { useTheme } from '@/contexts/ThemeContext';
import { useApp } from '@/contexts/AppContext';
import { s } from '@/lib/scale';

export default function Settings() {
  const router = useRouter();
  const { theme, toggle, name } = useTheme();
  const { signOut } = useApp();
  const [notifs, setNotifs] = React.useState(true);
  const [face, setFace] = React.useState(true);
  return (
    <Screen blobs={[{ x: -130, y: -60, size: 300 }, { x: 230, y: 560, size: 280 }]} style={{ paddingBottom: s(100) }}>
      <View style={{ marginTop: s(8) }}><Wordmark /></View>
      <View style={{ marginTop: s(22) }}><Heading title="Settings" /></View>
      <View style={{ marginTop: s(20) }}>
        <Row icon="bell" title="Notifications" subtitle="Gentle reminders" toggle={{ value: notifs, onChange: setNotifs }} />
        <Row icon="face" title="Face ID lock" subtitle="Open with biometrics" toggle={{ value: face, onChange: setFace }} />
        <Row icon="spark" title="Theme" subtitle={name === 'dark' ? 'Dark' : 'Light'} right="chevron" onPress={toggle} />
        <Row icon="globe" title="Language" subtitle="English" right="chevron" />
        <Row icon="help" title="Help center" subtitle="FAQ and support" right="chevron" />
      </View>
      <View style={{ marginTop: s(18) }}><GhostButton title="Log out" onPress={async () => { await signOut(); router.replace('/'); }} /></View>
      <View style={{ marginTop: s(10) }}><GhostButton title="Delete account and all data" textColor={theme.accent} borderColor="rgba(255,122,26,.45)" onPress={() => {}} /></View>
      <Text style={{ textAlign: 'center', color: theme.sub, fontSize: s(10), fontFamily: 'DMSans_400Regular', marginTop: s(10) }}>Deletion is permanent and removes all personas.</Text>
      <BottomNav active="Profile" />
    </Screen>
  );
}
