import React, { useEffect, useRef, useState } from 'react';
import { View, Text, TextInput, Pressable, ScrollView, ActivityIndicator } from 'react-native';
import { useLocalSearchParams } from 'expo-router';
import { LinearGradient } from 'expo-linear-gradient';
import { Screen } from '@/components/Screen';
import { BackPill } from '@/components/NavBits';
import { Card } from '@/components/Card';
import { Icon } from '@/components/Icon';
import { useTheme } from '@/contexts/ThemeContext';
import { useApp } from '@/contexts/AppContext';
import { s } from '@/lib/scale';
import { getToken } from '@/lib/api';
import { AudioModule, useAudioPlayer, useAudioPlayerStatus } from 'expo-audio';

function VoiceAudio({ uri, token }: { uri: string; token: string | null }) {
  const player = useAudioPlayer(token ? { uri, headers: { Authorization: `Bearer ${token}` } } : { uri });
  const status = useAudioPlayerStatus(player);
  const playing = !!status?.playing;
  return (
    <Pressable onPress={() => { try { if (playing) player.pause(); else { player.seekTo(0); player.play(); } } catch {} }} style={{ marginTop: s(8), paddingVertical: s(6), paddingHorizontal: s(10), borderRadius: s(12), backgroundColor: 'rgba(255,255,255,0.08)', alignSelf: 'flex-start' }}>
      <Text style={{ color: '#fff', fontSize: s(11) }}>{playing ? 'Pause voice' : 'Play voice'}</Text>
    </Pressable>
  );
}

export default function Chat() {
  const { personaId } = useLocalSearchParams<{ personaId?: string }>();
  const { theme } = useTheme();
  const { personas, sendChat, chatHistory, live, getPersonaVoice, setPersonaVoice, getMessageAudioStatus, messageAudioUrl, consent } = useApp();
  const persona = personas.find((p: any) => p.id === personaId) || personas[0];
  const [msg, setMsg] = useState('');
  const [messages, setMessages] = useState<any[]>([]);
  const [loadErr, setLoadErr] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);
  const [sending, setSending] = useState(false);
  const [voiceEnabled, setVoiceEnabled] = useState(false);
  const [voiceInfo, setVoiceInfo] = useState<any>(null);
  const [voiceBusy, setVoiceBusy] = useState(false);
  const [authToken, setAuthToken] = useState<string | null>(null);
  const pollers = useRef<Record<string, any>>({});

  useEffect(() => { getToken().then(setAuthToken).catch(() => setAuthToken(null)); }, []);
  useEffect(() => { AudioModule.setAudioModeAsync?.({ playsInSilentMode: true }).catch(() => {}); }, []);

  const load = async () => {
    if (!persona?.id) { setMessages([]); return; }
    if (!live) { setMessages([]); setLoadErr('Sign in to load chat.'); return; }
    setLoading(true); setLoadErr(null);
    try {
      const [h, v] = await Promise.all([chatHistory(persona.id), getPersonaVoice(persona.id).catch(() => null)]);
      setMessages(Array.isArray(h) ? h : []);
      if (v) { setVoiceInfo(v); setVoiceEnabled(!!v.is_voice_enabled); }
    } catch (e: any) {
      setMessages([]); setLoadErr(e?.message || 'Could not load messages.');
    } finally { setLoading(false); }
  };

  useEffect(() => { load(); return () => { Object.values(pollers.current).forEach(clearInterval); pollers.current = {}; }; }, [persona?.id, live]);

  const pollVoice = (messageId: string) => {
    if (!persona?.id || pollers.current[messageId]) return;
    pollers.current[messageId] = setInterval(async () => {
      try {
        const st = await getMessageAudioStatus(persona.id, messageId);
        setMessages((prev) => prev.map((m) => m.id === messageId ? { ...m, voice: { ...(m.voice || {}), requested: true, status: st.status, audio_url: st.audio_url || m.voice?.audio_url, error: st.error, format: st.format } } : m));
        if (st.status === 'ready' || st.status === 'failed' || st.status === 'not_requested' || st.status === 'unavailable') {
          clearInterval(pollers.current[messageId]);
          delete pollers.current[messageId];
        }
      } catch {}
    }, 2000);
  };

  useEffect(() => {
    messages.forEach((m) => { if (m?.voice?.requested && (m.voice.status === 'processing' || m.voice.status === 'queued') && m.id) pollVoice(m.id); });
  }, [messages.map(m => `${m.id}:${m.voice?.status}`).join('|')]);

  const toggleVoice = async () => {
    if (!persona?.id || voiceBusy) return;
    setVoiceBusy(true);
    try {
      const next = !voiceEnabled;
      const r = await setPersonaVoice(persona.id, next);
      setVoiceEnabled(!!r.is_voice_enabled);
      const v = await getPersonaVoice(persona.id).catch(() => null);
      if (v) setVoiceInfo(v);
    } catch (e: any) {
      setLoadErr(e?.message || 'Could not update voice setting.');
    } finally { setVoiceBusy(false); }
  };

  const send = async () => {
    const text = msg.trim();
    if (!text || !persona?.id || sending) return;
    setMsg(''); setSending(true); setLoadErr(null);
    setMessages((p) => [...p, { id: `u-${Date.now()}`, from: 'user', text }]);
    try {
      const wantVoice = !!voiceEnabled && !!consent.voice;
      const r = await sendChat(persona.id, text, wantVoice);
      const aiMsg: any = { id: r.messageId || `a-${Date.now()}`, from: 'ai', text: r.reply || '', voice: r.voice };
      setMessages((p) => [...p, aiMsg]);
      if (wantVoice && r.messageId && r.voice?.status === 'processing') pollVoice(r.messageId);
    } catch (e: any) {
      setLoadErr(e?.message || 'Message failed to send.');
    } finally { setSending(false); }
  };

  const name = persona?.name || 'Persona';
  const voiceAllowed = !!voiceInfo?.voice_reply_allowed;
  return (
    <Screen blobs={[{ x: 250, y: -60, size: 240 }, { x: -130, y: 640, size: 300 }]}>
      <View style={{ marginTop: s(4), flexDirection: 'row', justifyContent: 'space-between', alignItems: 'center' }}>
        <BackPill />
        <View style={{ flexDirection: 'row', alignItems: 'center', gap: s(10) }}>
          <View style={{ alignItems: 'flex-end' }}>
            <Text style={{ color: theme.text, fontSize: s(14), fontFamily: 'DMSans_500Medium' }}>{name}</Text>
            <Text style={{ color: theme.sub, fontSize: s(10), fontFamily: 'DMSans_400Regular' }}>AI persona</Text>
          </View>
          <View style={{ width: s(36), height: s(36), borderRadius: s(18), overflow: 'hidden', alignItems: 'center', justifyContent: 'center', backgroundColor: theme.card }}>
            <Text style={{ color: theme.text, fontSize: s(14), fontFamily: 'DMSans_600SemiBold' }}>{(name || '?')[0]}</Text>
          </View>
        </View>
      </View>

      <Card style={{ marginTop: s(14), paddingVertical: s(9), paddingHorizontal: s(14), borderRadius: s(16), gap: s(8) }}>
        <View style={{ flexDirection: 'row', alignItems: 'center', gap: s(8) }}>
          <Icon name="shield" size={s(14)} color={theme.accent} />
          <Text style={{ color: theme.sub, fontSize: s(11), fontFamily: 'DMSans_400Regular', flex: 1 }}>You are talking to an AI, not the real person.</Text>
        </View>
        <View style={{ flexDirection: 'row', alignItems: 'center', justifyContent: 'space-between' }}>
          <Text style={{ color: theme.sub, fontSize: s(11) }}>Persona voice {voiceEnabled ? 'enabled' : 'disabled'}{!consent.voice ? ' (user voice consent off)' : ''}</Text>
          <Pressable onPress={toggleVoice} disabled={voiceBusy || !persona}><Text style={{ color: theme.accent, fontSize: s(12) }}>{voiceBusy ? '...' : (voiceEnabled ? 'Disable' : 'Enable')}</Text></Pressable>
        </View>
        {voiceInfo && !voiceInfo.voice_reply_allowed ? <Text style={{ color: theme.sub, fontSize: s(11) }}>Voice replies require persona voice, user voice consent, and reference audio.</Text> : null}
      </Card>

      {!persona ? <Text style={{ color: theme.sub, marginTop: s(16) }}>Create a persona first.</Text> : null}
      {loadErr ? <Text style={{ color: '#FF7A1A', marginTop: s(8) }}>{loadErr}</Text> : null}
      {loading ? <View style={{ marginTop: s(16) }}><ActivityIndicator /></View> : null}
      <ScrollView style={{ marginTop: s(18), flex: 1 }} contentContainerStyle={{ gap: s(12), paddingBottom: s(90) }}>
        {persona && !loading && messages.length === 0 && !loadErr ? <Text style={{ color: theme.sub, fontSize: s(13) }}>No messages yet.</Text> : null}
        {messages.map((m: any, i: number) => (
          <View key={m.id || i} style={{ alignSelf: m.from === 'user' ? 'flex-end' : 'flex-start', maxWidth: '78%' }}>
            {m.from === 'user' ? (
              Array.isArray(theme.primaryBg) ? <LinearGradient colors={theme.primaryBg} start={{ x: 0, y: 0.5 }} end={{ x: 1, y: 0.5 }} style={{ paddingVertical: s(12), paddingHorizontal: s(16), borderRadius: s(20), borderBottomRightRadius: s(6) }}><Text style={{ color: theme.primaryText, fontSize: s(14), fontFamily: 'DMSans_400Regular' }}>{m.text}</Text></LinearGradient>
                : <View style={{ backgroundColor: theme.primaryBg as string, paddingVertical: s(12), paddingHorizontal: s(16), borderRadius: s(20), borderBottomRightRadius: s(6) }}><Text style={{ color: theme.primaryText, fontSize: s(14), fontFamily: 'DMSans_400Regular' }}>{m.text}</Text></View>
            ) : (
              <Card style={{ paddingVertical: s(12), paddingHorizontal: s(16), borderRadius: s(20), borderBottomLeftRadius: s(6) }}>
                <Text style={{ color: theme.text, fontSize: s(14), fontFamily: 'DMSans_400Regular' }}>{m.text}</Text>
                {m.voice?.requested ? <Text style={{ color: theme.sub, fontSize: s(11), marginTop: s(6) }}>Voice: {m.voice.status || 'unknown'}{m.voice.error ? ` - ${m.voice.error}` : ''}</Text> : null}
                {m.voice?.status === 'ready' ? <VoiceAudio uri={m.voice.audio_url || messageAudioUrl(persona.id, m.id)} token={authToken} /> : null}
              </Card>
            )}
          </View>
        ))}
      </ScrollView>
      <View style={{ position: 'absolute', left: s(20), right: s(20), bottom: s(34) }}>
        <Card style={{ height: s(54), borderRadius: s(27), paddingLeft: s(8), paddingRight: s(7), flexDirection: 'row', alignItems: 'center', gap: s(10) }}>
          <View style={{ width: s(36), height: s(36), borderRadius: s(18), backgroundColor: theme.iconBg, alignItems: 'center', justifyContent: 'center' }}><Icon name="plus" size={s(18)} color={theme.text} /></View>
          <TextInput value={msg} onChangeText={setMsg} placeholder={voiceEnabled && consent.voice ? 'Say something... (voice reply on)' : 'Say something...'} placeholderTextColor={theme.sub} style={{ flex: 1, color: theme.text, fontSize: s(13), fontFamily: 'DMSans_400Regular' }} editable={!!persona && live && !sending} />
          <Pressable onPress={send} disabled={sending || !persona} style={{ width: s(40), height: s(40), borderRadius: s(20), overflow: 'hidden', opacity: sending ? 0.6 : 1 }}>
            {Array.isArray(theme.primaryBg) ? <LinearGradient colors={theme.primaryBg} start={{ x: 0, y: 0.5 }} end={{ x: 1, y: 0.5 }} style={{ flex: 1, alignItems: 'center', justifyContent: 'center' }}><Icon name="send" size={s(17)} color={theme.primaryText} /></LinearGradient>
              : <View style={{ flex: 1, backgroundColor: theme.primaryBg as string, alignItems: 'center', justifyContent: 'center' }}><Icon name="send" size={s(17)} color={theme.primaryText} /></View>}
          </Pressable>
        </Card>
      </View>
    </Screen>
  );
}
