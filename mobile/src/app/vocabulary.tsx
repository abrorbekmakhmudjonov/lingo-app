import { Text } from 'react-native';

import { UnitList } from '@/components/UnitList';
import { C, Screen, s } from '@/components/ui';
import { wordCount } from '@/course/counts';
import { useProgress } from '@/course/progress';

/** Vocabulary: A1 and A2 units in one column; a unit opens its word cards. */
export default function Vocabulary() {
  const progress = useProgress();
  return (
    <Screen>
      <Text style={[s.p, { color: C.muted }]}>Darsni tanlang va soʻzlarni kartochkalar bilan oʻrganing.</Text>
      <UnitList href={(u) => `/unit/${u.unit}/words`} count={(u) => wordCount(u.unit, progress)} />
    </Screen>
  );
}
