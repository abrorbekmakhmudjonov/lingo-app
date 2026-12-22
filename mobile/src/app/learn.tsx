import Ionicons from '@expo/vector-icons/Ionicons';
import { Text, View } from 'react-native';

import { ListRow, TabScreen } from '@/components/Shell';
import { C } from '@/components/ui';
import { LEVEL_INFO, exerciseCount, hasContent, levelUnits, sumCounts } from '@/course/counts';
import { useProgress } from '@/course/progress';

/** Learn: all levels A1–C1 with their lessons and exercises. */
export default function Learn() {
  const p = useProgress();
  return (
    <TabScreen tab="learn" title="A1 – C1">
      <View style={{ alignItems: 'center', gap: 6, marginVertical: 8 }}>
        <View style={{ width: 110, height: 110, borderRadius: 55, backgroundColor: C.tealSoft, alignItems: 'center', justifyContent: 'center' }}>
          <Ionicons name="school" size={60} color={C.teal} />
        </View>
        <Text style={{ color: C.ink, fontSize: 26, fontWeight: '800', textAlign: 'center', marginTop: 8 }}>A1 – C1{'\n'}darajalar</Text>
        <Text style={{ color: C.muted, fontSize: 15, textAlign: 'center', lineHeight: 21 }}>
          Har bir daraja uchun toʻliq{'\n'}oʻquv materiali
        </Text>
      </View>
      {LEVEL_INFO.map(({ level }) => {
        const units = levelUnits(level);
        const ok = units.length > 0;
        const c = sumCounts(units, (n) => exerciseCount(n, p));
        return (
          <ListRow
            key={level}
            href={`/learn/${level}`}
            level={level}
            title={level}
            sub={ok ? `${units.length} dars · ${c.total} mashq` : 'Tez kunda'}
            value={ok ? c.done / c.total : undefined}
            disabled={!ok}
          />
        );
      })}
    </TabScreen>
  );
}
