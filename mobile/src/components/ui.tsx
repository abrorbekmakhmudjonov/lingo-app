import Ionicons from '@expo/vector-icons/Ionicons';
import { useAudioPlayer, useAudioPlayerStatus } from 'expo-audio';
import { useEffect, useRef, useState, type ReactNode } from 'react';
import {
  ActivityIndicator,
  Pressable,
  ScrollView,
  StyleSheet,
  Text,
  View,
  type GestureResponderEvent,
  type StyleProp,
  type ViewStyle,
} from 'react-native';

import { audioSizeLabel, downloadAudio, isDownloaded, localAudioUri } from '@/course/audio';

// App palette (purple design): lavender page, white cards, violet primary, amber accent.
// `teal` / `tealSoft` / `coral` are the historic key names: primary, primary tint, accent.
export const C = {
  page: '#F4F3FF',
  card: '#FFFFFF',
  line: '#E7E5F7',
  ink: '#1B1A3A',
  muted: '#6E6C8C',
  teal: '#5B4BE0',
  tealSoft: '#ECEAFE',
  coral: '#F59E0B',
  coralSoft: '#FDF0D5',
  good: '#22A45D',
  goodSoft: '#DDF3E6',
  bad: '#E5484D',
  badSoft: '#FCE1E2',
};

/** The violet gradient of the big header cards. */
export const GRAD = ['#7B6CF6', '#5443D6'] as const;

/** One colour per level badge (A1 … C2). */
export const LEVEL_COLOR: Record<string, string> = {
  A1: '#6366F1',
  A2: '#3B82F6',
  B1: '#8B5CF6',
  B2: '#F59E0B',
  C1: '#1E1B6B',
  C2: '#0F766E',
};

/** A round level badge like "A1". */
export function LevelBadge({ level, size = 46, muted }: { level: string; size?: number; muted?: boolean }) {
  return (
    <View
      style={{
        width: size,
        height: size,
        borderRadius: size / 2,
        backgroundColor: muted ? C.line : LEVEL_COLOR[level] ?? C.teal,
        alignItems: 'center',
        justifyContent: 'center',
      }}
    >
      <Text style={{ color: muted ? C.muted : '#fff', fontWeight: '800', fontSize: size * 0.36 }}>{level}</Text>
    </View>
  );
}

/** Thin progress bar. */
export function Bar({ value, color = C.teal, height = 5, track = C.line }: { value: number; color?: string; height?: number; track?: string }) {
  return (
    <View style={{ height, backgroundColor: track, borderRadius: height / 2, overflow: 'hidden' }}>
      <View style={{ height, borderRadius: height / 2, backgroundColor: color, width: `${Math.max(0, Math.min(1, value)) * 100}%` }} />
    </View>
  );
}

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

/** Speeds the rate button cycles through (2× is the most phones allow). */
const RATES = [1, 1.25, 1.5, 2];
const rateLabel = (r: number) => `${String(r).replace('.', ',')}×`;

/**
 * One recording from the course audio. Until it is on the phone this shows a download
 * button; once downloaded it is the play / pause bar (and starts playing right away).
 */
export function AudioBar({ id }: { id: string }) {
  const [state, setState] = useState<'missing' | 'loading' | 'error' | 'ready'>(() =>
    isDownloaded(id) ? 'ready' : 'missing',
  );
  const [justDownloaded, setJustDownloaded] = useState(false);
  useEffect(() => {
    setState(isDownloaded(id) ? 'ready' : 'missing');
    setJustDownloaded(false);
  }, [id]);
  const download = async () => {
    setState('loading');
    try {
      await downloadAudio(id);
      setJustDownloaded(true);
      setState('ready');
    } catch {
      setState('error');
    }
  };
  if (state === 'ready') return <PlayerBar key={id} uri={localAudioUri(id)} autoPlay={justDownloaded} />;
  return (
    <View style={s.audio}>
      <Pressable
        onPress={download}
        disabled={state === 'loading'}
        style={[s.play, state === 'loading' && { opacity: 0.6 }]}
        accessibilityLabel="Audioni yuklab olish"
      >
        {state === 'loading' ? (
          <ActivityIndicator color="#fff" />
        ) : (
          <Ionicons name={state === 'error' ? 'refresh' : 'cloud-download-outline'} size={22} color="#fff" />
        )}
      </Pressable>
      <Pressable onPress={download} disabled={state === 'loading'} style={{ flex: 1 }}>
        <Text style={[s.p, { fontWeight: '700', color: C.teal }]}>
          {state === 'loading' ? 'Yuklanmoqda…' : state === 'error' ? 'Yuklab boʻlmadi' : 'Audioni yuklab olish'}
        </Text>
        <Text style={s.time}>
          {state === 'error' ? 'Internetni tekshirib, qayta bosing' : `${audioSizeLabel(id)} · keyin internetsiz ishlaydi`}
        </Text>
      </Pressable>
    </View>
  );
}

/** Play / pause bar for a recording that is already on the phone. */
function PlayerBar({ uri, autoPlay }: { uri: string; autoPlay: boolean }) {
  const player = useAudioPlayer(uri);
  const st = useAudioPlayerStatus(player);
  const started = useRef(false);
  useEffect(() => {
    if (autoPlay && st.isLoaded && !started.current) {
      started.current = true;
      player.play();
    }
  }, [autoPlay, st.isLoaded, player]);
  // Kept in React state: setting player.playbackRate alone never re-renders the label,
  // and Android drops the rate when playback (re)starts, so it is re-applied below.
  const [rate, setRate] = useState(1);
  useEffect(() => {
    if (st.playing) player.setPlaybackRate(rate, 'high');
  }, [player, rate, st.playing]);
  // Touch-and-drag seeking on the progress bar: while the finger is down the bar follows it
  // (drag), and the player jumps there when the finger lifts.
  const [drag, setDrag] = useState<number | null>(null);
  const bar = useRef({ left: 0, width: 1 });
  const fracAt = (pageX: number) => Math.max(0, Math.min(1, (pageX - bar.current.left) / bar.current.width));
  const seekHandlers = {
    onStartShouldSetResponder: () => !!st.duration,
    onMoveShouldSetResponder: () => !!st.duration,
    onResponderTerminationRequest: () => false,
    onResponderGrant: (e: GestureResponderEvent) => {
      const { pageX, locationX } = e.nativeEvent;
      bar.current.left = pageX - locationX;
      setDrag(fracAt(pageX));
    },
    onResponderMove: (e: GestureResponderEvent) => setDrag(fracAt(e.nativeEvent.pageX)),
    onResponderRelease: (e: GestureResponderEvent) => {
      const f = fracAt(e.nativeEvent.pageX);
      setDrag(null);
      if (st.duration) player.seekTo(f * st.duration);
    },
    onResponderTerminate: () => setDrag(null),
  };
  const pct = drag ?? (st.duration ? Math.min(1, st.currentTime / st.duration) : 0);
  const shownTime = drag != null && st.duration ? drag * st.duration : st.currentTime || 0;
  const toggle = () => {
    if (st.playing) player.pause();
    else {
      if (st.duration && st.currentTime >= st.duration - 0.2) player.seekTo(0);
      player.play();
      player.setPlaybackRate(rate, 'high');
    }
  };
  const nextRate = () => {
    const next = RATES[(RATES.indexOf(rate) + 1) % RATES.length];
    setRate(next);
    player.setPlaybackRate(next, 'high');
  };
  const fmt = (t: number) => `${Math.floor(t / 60)}:${String(Math.floor(t % 60)).padStart(2, '0')}`;
  return (
    <View style={s.audio}>
      <Pressable onPress={toggle} style={s.play} accessibilityLabel={st.playing ? 'Pauza' : 'Tinglash'}>
        <Ionicons name={st.playing ? 'pause' : 'play'} size={22} color="#fff" />
      </Pressable>
      <View style={{ flex: 1 }}>
        <View
          style={s.seek}
          onLayout={(e) => (bar.current.width = Math.max(1, e.nativeEvent.layout.width))}
          accessibilityRole="adjustable"
          accessibilityLabel="Audio joyi"
          {...seekHandlers}
        >
          <View style={s.track} pointerEvents="none">
            <View style={[s.fill, { width: `${pct * 100}%` }]} />
          </View>
          <View style={[s.thumb, { left: `${pct * 100}%` }]} pointerEvents="none" />
        </View>
        <Text style={s.time}>
          {fmt(shownTime)} / {fmt(st.duration || 0)}
        </Text>
      </View>
      <Pressable
        onPress={nextRate}
        style={s.rate}
        accessibilityLabel={`Tezlik ${rateLabel(rate)}`}
      >
        <Text style={s.rateText}>{rateLabel(rate)}</Text>
      </Pressable>
    </View>
  );
}

export const s = StyleSheet.create({
  screen: { padding: 16, paddingBottom: 48, maxWidth: 720, width: '100%', alignSelf: 'center' },
  card: { backgroundColor: C.card, borderColor: C.line, borderWidth: 1, borderRadius: 16, padding: 14, marginBottom: 10, shadowColor: '#3B2FA0', shadowOpacity: 0.06, shadowRadius: 10, shadowOffset: { width: 0, height: 3 }, elevation: 1 },
  kicker: { color: C.coral, fontSize: 12, fontWeight: '700', letterSpacing: 1.2, textTransform: 'uppercase' },
  h: { color: C.ink, fontSize: 20, fontWeight: '800' },
  de: { color: C.ink, fontSize: 17, lineHeight: 24 },
  uz: { color: C.muted, fontSize: 14, lineHeight: 20 },
  p: { color: C.ink, fontSize: 15, lineHeight: 22 },
  btn: { flexDirection: 'row', gap: 8, alignItems: 'center', justifyContent: 'center', borderRadius: 14, paddingVertical: 12, paddingHorizontal: 16 },
  btnPrimary: { backgroundColor: C.teal },
  btnGhost: { backgroundColor: 'transparent', borderWidth: 1.5, borderColor: C.teal },
  btnText: { fontSize: 15, fontWeight: '700' },
  audio: { flexDirection: 'row', alignItems: 'center', gap: 12, backgroundColor: C.tealSoft, borderRadius: 12, padding: 10, marginBottom: 12 },
  play: { width: 44, height: 44, borderRadius: 22, backgroundColor: C.teal, alignItems: 'center', justifyContent: 'center' },
  track: { height: 6, borderRadius: 3, backgroundColor: '#fff', overflow: 'hidden' },
  fill: { height: 6, backgroundColor: C.teal },
  seek: { height: 28, justifyContent: 'center' },
  thumb: { position: 'absolute', width: 16, height: 16, marginLeft: -8, borderRadius: 8, backgroundColor: C.teal, borderWidth: 2, borderColor: '#fff' },
  time: { color: C.muted, fontSize: 12, marginTop: 0 },
  rate: { paddingHorizontal: 8, paddingVertical: 6, borderRadius: 8, backgroundColor: '#fff' },
  rateText: { color: C.teal, fontWeight: '700', fontSize: 13 },
  chip: { borderWidth: 1.5, borderColor: C.line, backgroundColor: '#fff', borderRadius: 10, paddingVertical: 9, paddingHorizontal: 12 },
  chipText: { color: C.ink, fontSize: 16 },
});
