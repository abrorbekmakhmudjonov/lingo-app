import Ionicons from '@expo/vector-icons/Ionicons';
import { useLocalSearchParams } from 'expo-router';
import { Text, View } from 'react-native';

import { GradCard, ListRow, TabScreen } from '@/components/Shell';
import { exerciseCount, levelName, levelUnits, sumCounts } from '@/course/counts';
import { useProgress } from '@/course/progress';

/** One level's units for lessons; a unit opens its texts, grammar and exercises. */
export default function LearnLevel() {
  const level = String(useLocalSearchParams<{ level: string }>().level);
  const p = useProgress();
  const units = levelUnits(level);
  const all = sumCounts(units, (n) => exerciseCount(n, p));
  return (
    <TabScreen tab="learn" title={level} back>
      <GradCard style={{ flexDirection: 'row', alignItems: 'center' }}>
        <View style={{ flex: 1 }}>
          <Text style={{ color: '#fff', fontSize: 18, fontWeight: '800' }}>{level} – {levelName(level)}</Text>
          <Text style={{ color: '#E5E1FF', fontSize: 13, marginTop: 4 }}>{units.length} dars · {all.total} mashq · bajarildi {all.done}</Text>
        </View>
        <Ionicons name="bar-chart" size={26} color="#fff" />
      </GradCard>
      {units.map((u, i) => {
        const c = exerciseCount(u.unit, p);
        return (
          <ListRow
            key={u.unit}
            href={`/unit/${u.unit}`}
            badge={`${level}.${i + 1}`}
            title={u.title_de}
            sub={`${u.title_uz} · ${c.done}/${c.total} mashq`}
            value={c.done / c.total}
          />
        );
      })}
    </TabScreen>
  );
}
