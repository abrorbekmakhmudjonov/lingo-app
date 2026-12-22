import Ionicons from '@expo/vector-icons/Ionicons';
import { Text, View } from 'react-native';

import { GradCard, ListRow, TabScreen } from '@/components/Shell';
import { C } from '@/components/ui';
import { LEVEL_INFO, hasContent, levelUnits, sumCounts, wordCount } from '@/course/counts';
import { UNITS } from '@/course/data';
import { useProgress } from '@/course/progress';

const fmt = (n: number) => n.toLocaleString('de-DE');

/** Vocabulary: total words, then one row per level with its word count. */
export default function Vocabulary() {
  const p = useProgress();
  const all = sumCounts(UNITS, (n) => wordCount(n, p));
  return (
    <TabScreen tab="vocabulary" title="Lugʻat">
      <GradCard style={{ alignItems: 'flex-start' }}>
        <Ionicons name="book" size={44} color="#fff" style={{ alignSelf: 'center', marginBottom: 6 }} />
        <Text style={{ color: '#E5E1FF', fontSize: 13 }}>Sizning lugʻatingiz</Text>
        <View style={{ flexDirection: 'row', alignItems: 'flex-end', width: '100%' }}>
          <Text style={{ color: '#fff', fontSize: 30, fontWeight: '800', flex: 1 }}>
            {fmt(all.total)} <Text style={{ fontSize: 20, fontWeight: '600' }}>soʻz</Text>
          </Text>
          <Ionicons name="bar-chart" size={26} color="#fff" />
        </View>
        <Text style={{ color: '#E5E1FF', fontSize: 12, marginTop: 4 }}>Oʻrganildi: {fmt(all.done)}</Text>
      </GradCard>

      <Text style={{ color: C.ink, fontSize: 18, fontWeight: '800', marginTop: 6 }}>Darajalaringiz</Text>
      {LEVEL_INFO.map(({ level }) => {
        const ok = hasContent(level);
        const c = sumCounts(levelUnits(level), (n) => wordCount(n, p));
        return (
          <ListRow
            key={level}
            href={`/vocab/${level}`}
            level={level}
            title={level}
            sub={ok ? `${fmt(c.total)} soʻz` : 'Tez kunda'}
            value={ok ? c.done / c.total : undefined}
            disabled={!ok}
          />
        );
      })}
    </TabScreen>
  );
}
