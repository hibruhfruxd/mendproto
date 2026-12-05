import React, { useState } from 'react';
import { View, Text } from 'react-native';
import { useRouter } from 'expo-router';
import * as DocumentPicker from 'expo-document-picker';
import { Screen } from '@/components/Screen';
import { BackPill, ProgressSegments } from '@/components/NavBits';
import { Heading } from '@/components/Type';
import { Row } from '@/components/Row';
import { useApp } from '@/contexts/AppContext';
import { s } from '@/lib/scale';

export default function AddSource() {
  const router = useRouter();
  const { personas, live } = useApp();
  const [busy, setBusy] = useState(false);
  const pick = async (sourceType: string) => {
    if (busy) return;
    setBusy(true);
    try {
      const res = await DocumentPicker.getDocumentAsync({ copyToCacheDirectory: true, multiple: false });
      if (res.canceled) return;
      const file = res.assets[0];
      router.push({ pathname: '/processing', params: { uri: file.uri, name: file.name, mimeType: file.mimeType || 'application/octet-stream', sourceType, personaId: personas[0]?.id || '' } });
    } finally { setBusy(false); }
  };
  return (
    <Screen blobs={[{ x: 250, y: -60, size: 260 }, { x: -130, y: 600, size: 320 }]}>
      <BackPill right="1 / 4" />
      <ProgressSegments total={4} filled={1} />
      <View style={{ marginTop: s(22) }}><Heading title="Add memories" sub="Choose what to share. Nothing is read until you approve it." /></View>
      <View style={{ marginTop: s(22) }}>
        <Row icon="pen" title="Write a note" subtitle="Type a memory" right="chevron" onPress={() => pick('letter_note')} />
        <Row icon="mic" title="Voice recording" subtitle="Record or upload" right="chevron" onPress={() => pick('audio')} />
        <Row icon="image" title="Photos and albums" subtitle="Pick specific items" right="chevron" onPress={() => pick('image')} />
        <Row icon="chat" title="Chat export" subtitle="WhatsApp or Telegram" right="chevron" onPress={() => pick('chat_export')} />
        <Row icon="file" title="Letters and documents" subtitle="PDF or text" right="chevron" onPress={() => pick('document')} />
      </View>
      {!live ? <Text style={{ marginTop: s(8), color: '#FF7A1A', fontSize: s(11), fontFamily: 'DMSans_400Regular' }}>Backend not connected; using mock processing flow.</Text> : null}
    </Screen>
  );
}
