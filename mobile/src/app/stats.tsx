import { useState } from 'react';
import { Pressable, Text, View } from 'react-native';
import Svg, { Circle, Defs, LinearGradient, Line, Path, Stop } from 'react-native-svg';

import { TabScreen } from '@/components/Shell';
import { C } from '@/components/ui';
import { exerciseCount, lastDays, streak, sumCounts, wordCount } from '@/course/counts';
import { UNITS } from '@/course/data';
import { useProgress } from '@/course/progress';

const WEEKDAY = ['Ya', 'Du', 'Se', 'Ch', 'Pa', 'Ju', 'Sh'];
const RANGES = [
  { id: 7, label: '7 kun' },
  { id: 30, label: '30 kun' },
  { id: 0, label: 'Hammasi' },
] as const;

/** Statistics: words learned per day and a few totals. */
export default function Stats() {
  const p = useProgress();
  const [range, setRange] = useState<7 | 30 | 0>(7);
  const dates = Object.keys(p.days).sort();
  const span = range || Math.max(7, dates.length ? Math.ceil((Date.now() - new Date(dates[0]).getTime()) / 864e5) + 1 : 7);
  const series = lastDays(p.days, span);
  const words = series.reduce((a, d) => a + d.day.w, 0);
  const totalWords = sumCounts(UNITS, (n) => wordCount(n, p));
  const ex = sumCounts(UNITS, (n) => exerciseCount(n, p));
  const xp = totalWords.done * 5 + ex.done * 20;

  return (
    <TabScreen tab="profile" title="Statistika" back>
      <View style={{ flexDirection: 'row', gap: 8 }}>
        {RANGES.map((r) => {
          const on = r.id === range;
          return (
            <Pressable
              key={r.id}
              onPress={() => setRange(r.id)}
              style={{ flex: 1, paddingVertical: 10, borderRadius: 12, alignItems: 'center', backgroundColor: on ? C.teal : C.tealSoft }}
            >
              <Text style={{ color: on ? '#fff' : C.teal, fontWeight: '800' }}>{r.label}</Text>
            </Pressable>
          );
        })}
      </View>

      <View style={{ backgroundColor: C.card, borderRadius: 20, borderWidth: 1, borderColor: C.line, padding: 14 }}>
        <View style={{ alignSelf: 'flex-end', backgroundColor: C.tealSoft, borderRadius: 10, paddingHorizontal: 10, paddingVertical: 4 }}>
          <Text style={{ color: C.ink, fontWeight: '800' }}>{words} soʻz</Text>
        </View>
        <Chart values={series.map((d) => d.day.w)} labels={series.map((d) => (span <= 7 ? WEEKDAY[d.date.getDay()] : ''))} />
      </View>

      <Text style={{ color: C.ink, fontSize: 18, fontWeight: '800', marginTop: 6 }}>Yutuqlaringiz</Text>
      <View style={{ flexDirection: 'row', gap: 10 }}>
        <Stat emoji="🔥" value={String(streak(p.days))} label="Ketma-ket kun" />
        <Stat emoji="⭐" value={xp.toLocaleString('de-DE')} label="Jami ball" />
        <Stat emoji="🎯" value={`${ex.total ? Math.round((ex.done / ex.total) * 100) : 0}%`} label="Mashqlar" />
      </View>

      <View style={{ backgroundColor: C.tealSoft, borderRadius: 18, padding: 16, flexDirection: 'row', alignItems: 'center', gap: 12 }}>
        <Text style={{ fontSize: 28 }}>🏆</Text>
        <View style={{ flex: 1 }}>
          <Text style={{ color: C.ink, fontWeight: '800', fontSize: 16 }}>Ajoyib!</Text>
          <Text style={{ color: C.muted, fontSize: 13 }}>Siz yaxshi natijalarga erishyapsiz.</Text>
        </View>
      </View>
    </TabScreen>
  );
}

function Stat({ emoji, value, label }: { emoji: string; value: string; label: string }) {
  return (
    <View style={{ flex: 1, backgroundColor: C.card, borderRadius: 16, borderWidth: 1, borderColor: C.line, padding: 12, alignItems: 'center', gap: 2 }}>
      <Text style={{ fontSize: 22 }}>{emoji}</Text>
      <Text style={{ color: C.ink, fontSize: 18, fontWeight: '800' }}>{value}</Text>
      <Text style={{ color: C.muted, fontSize: 11, textAlign: 'center' }}>{label}</Text>
    </View>
  );
}

/** Line chart with a soft fill under the line. */
function Chart({ values, labels }: { values: number[]; labels: string[] }) {
  const [w, setW] = useState(300);
  const h = 150;
  const pad = 26;
  const max = Math.max(5, ...values);
  const step = values.length > 1 ? (w - pad - 8) / (values.length - 1) : 0;
  const pts = values.map((v, i) => [pad + i * step, 8 + (h - 16) * (1 - v / max)] as const);
  const line = pts.map(([x, y], i) => `${i ? 'L' : 'M'}${x},${y}`).join(' ');
  const area = `${line} L${pts[pts.length - 1][0]},${h - 8} L${pad},${h - 8} Z`;
  return (
    <View onLayout={(e) => setW(e.nativeEvent.layout.width)}>
      <Svg width={w} height={h}>
        <Defs>
          <LinearGradient id="fill" x1="0" y1="0" x2="0" y2="1">
            <Stop offset="0" stopColor={C.teal} stopOpacity={0.25} />
            <Stop offset="1" stopColor={C.teal} stopOpacity={0} />
          </LinearGradient>
        </Defs>
        {[0, 0.5, 1].map((f) => (
          <Line key={f} x1={pad} x2={w} y1={8 + (h - 16) * f} y2={8 + (h - 16) * f} stroke={C.line} strokeWidth={1} />
        ))}
        <Path d={area} fill="url(#fill)" />
        <Path d={line} stroke={C.teal} strokeWidth={2.5} fill="none" />
        {values.length <= 7 ? pts.map(([x, y], i) => <Circle key={i} cx={x} cy={y} r={4} fill={C.teal} />) : null}
      </Svg>
      <Text style={{ position: 'absolute', left: 0, top: 0, color: C.muted, fontSize: 11 }}>{max}</Text>
      <Text style={{ position: 'absolute', left: 0, top: h - 20, color: C.muted, fontSize: 11 }}>0</Text>
      {labels.some(Boolean) ? (
        <View style={{ flexDirection: 'row', marginLeft: pad - 12, marginRight: -4 }}>
          {labels.map((l, i) => (
            <Text key={i} style={{ flex: 1, textAlign: 'center', color: C.muted, fontSize: 12 }}>{l}</Text>
          ))}
        </View>
      ) : null}
    </View>
  );
}
