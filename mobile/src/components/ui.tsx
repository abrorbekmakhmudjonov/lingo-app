import Ionicons from '@expo/vector-icons/Ionicons';
import { useAudioPlayer, useAudioPlayerStatus } from 'expo-audio';
import type { ReactNode } from 'react';
import { Pressable, ScrollView, StyleSheet, Text, View, type StyleProp, type ViewStyle } from 'react-native';

import { AUDIO } from '@/course/data';

// The book's palette: cream page, teal, coral.
export const C = {
  page: '#F6F0E3',
  card: '#FFFAF0',
  line: '#E4DCCB',
  ink: '#1F2A2B',
  muted: '#6B6F6A',
  teal: '#116468',
  tealSoft: '#D7E8E6',
  coral: '#DF6A4F',
  coralSoft: '#F8DDD5',
  good: '#2E7D4F',
  goodSoft: '#DCEFE2',
  bad: '#B3261E',
  badSoft: '#F6DAD7',
};

export type IconName = React.ComponentProps<typeof Ionicons>['name'];

export function Screen({ children }: { children: ReactNode }) {
  return (
    <ScrollView style={{ backgroundColor: C.page }} contentContainerStyle={s.screen}>
      {children}
    </ScrollView>
  );
}

export function Card({ children, style }: { children: ReactNode; style?: StyleProp<ViewStyle> }) {
  return <View style={[s.card, style]}>{children}</View>;
}

export function H({ children, kicker }: { children: ReactNode; kicker?: string }) {
  return (
    <View style={{ marginTop: 18, marginBottom: 8 }}>
      {kicker ? <Text style={s.kicker}>{kicker}</Text> : null}
      <Text style={s.h}>{children}</Text>
    </View>
  );
}

export function Btn({
  title,
  onPress,
  kind = 'primary',
  icon,
  disabled,
}: {
  title: string;
  onPress: () => void;
  kind?: 'primary' | 'ghost';
  icon?: IconName;
  disabled?: boolean;
}) {
  const primary = kind === 'primary';
  return (
    <Pressable
      onPress={onPress}
      disabled={disabled}
      style={({ pressed }) => [s.btn, primary ? s.btnPrimary : s.btnGhost, (pressed || disabled) && { opacity: 0.6 }]}
    >
      {icon ? <Ionicons name={icon} size={18} color={primary ? '#fff' : C.teal} /> : null}
      <Text style={[s.btnText, { color: primary ? '#fff' : C.teal }]}>{title}</Text>
    </Pressable>
  );
}

/** Play / pause bar for one recording from the course audio. */
export function AudioBar({ id }: { id: string }) {
  const player = useAudioPlayer(AUDIO[id]);
  const st = useAudioPlayerStatus(player);
  const pct = st.duration ? Math.min(1, st.currentTime / st.duration) : 0;
  const toggle = () => {
    if (st.playing) player.pause();
    else {
      if (st.duration && st.currentTime >= st.duration - 0.2) player.seekTo(0);
      player.play();
    }
  };
  const fmt = (t: number) => `${Math.floor(t / 60)}:${String(Math.floor(t % 60)).padStart(2, '0')}`;
  return (
    <View style={s.audio}>
      <Pressable onPress={toggle} style={s.play} accessibilityLabel={st.playing ? 'Pauza' : 'Tinglash'}>
        <Ionicons name={st.playing ? 'pause' : 'play'} size={22} color="#fff" />
      </Pressable>
      <View style={{ flex: 1 }}>
        <View style={s.track}>
          <View style={[s.fill, { width: `${pct * 100}%` }]} />
        </View>
        <Text style={s.time}>
          {fmt(st.currentTime || 0)} / {fmt(st.duration || 0)}
        </Text>
      </View>
      <Pressable
        onPress={() => {
          player.playbackRate = player.playbackRate < 1 ? 1 : 0.75;
        }}
        style={s.rate}
      >
        <Text style={s.rateText}>{player.playbackRate < 1 ? '0.75×' : '1×'}</Text>
      </Pressable>
    </View>
  );
}

export const s = StyleSheet.create({
  screen: { padding: 16, paddingBottom: 48, maxWidth: 720, width: '100%', alignSelf: 'center' },
  card: { backgroundColor: C.card, borderColor: C.line, borderWidth: 1, borderRadius: 12, padding: 14, marginBottom: 10 },
  kicker: { color: C.coral, fontSize: 12, fontWeight: '700', letterSpacing: 1.2, textTransform: 'uppercase' },
  h: { color: C.ink, fontSize: 20, fontWeight: '800' },
  de: { color: C.ink, fontSize: 17, lineHeight: 24 },
  uz: { color: C.muted, fontSize: 14, lineHeight: 20 },
  p: { color: C.ink, fontSize: 15, lineHeight: 22 },
  btn: { flexDirection: 'row', gap: 8, alignItems: 'center', justifyContent: 'center', borderRadius: 10, paddingVertical: 12, paddingHorizontal: 16 },
  btnPrimary: { backgroundColor: C.teal },
  btnGhost: { backgroundColor: 'transparent', borderWidth: 1.5, borderColor: C.teal },
  btnText: { fontSize: 15, fontWeight: '700' },
  audio: { flexDirection: 'row', alignItems: 'center', gap: 12, backgroundColor: C.tealSoft, borderRadius: 12, padding: 10, marginBottom: 12 },
  play: { width: 44, height: 44, borderRadius: 22, backgroundColor: C.teal, alignItems: 'center', justifyContent: 'center' },
  track: { height: 6, borderRadius: 3, backgroundColor: '#fff', overflow: 'hidden' },
  fill: { height: 6, backgroundColor: C.teal },
  time: { color: C.muted, fontSize: 12, marginTop: 4 },
  rate: { paddingHorizontal: 8, paddingVertical: 6, borderRadius: 8, backgroundColor: '#fff' },
  rateText: { color: C.teal, fontWeight: '700', fontSize: 13 },
  chip: { borderWidth: 1.5, borderColor: C.line, backgroundColor: '#fff', borderRadius: 10, paddingVertical: 9, paddingHorizontal: 12 },
  chipText: { color: C.ink, fontSize: 16 },
});
