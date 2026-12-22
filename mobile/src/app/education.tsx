import { Text } from 'react-native';

import { UnitList } from '@/components/UnitList';
import { C, Screen, s } from '@/components/ui';
import { exerciseCount } from '@/course/counts';
import { useProgress } from '@/course/progress';

/** Education: A1 and A2 units in one column; a unit opens its texts, grammar and exercises. */
export default function Education() {
  const progress = useProgress();
  return (
    <Screen>
      <Text style={[s.p, { color: C.muted }]}>30 dars · audio, grammatika va mashqlar bilan</Text>
      <UnitList href={(u) => `/unit/${u.unit}`} count={(u) => exerciseCount(u.unit, progress)} />
    </Screen>
  );
}
