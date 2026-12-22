import Ionicons from '@expo/vector-icons/Ionicons';
import { Link, type Href } from 'expo-router';
import { Pressable, Text, View } from 'react-native';

import { C, Card, s, type IconName } from '@/components/ui';
import { exerciseCount, wordCount } from '@/course/counts';
import { UNITS } from '@/course/data';
import { useProgress } from '@/course/progress';

/** Home: two sections in one column, Vocabulary first, then Education. Each opens the A1 and A2 units. */
export default function Home() {
  const progress = useProgress();
  const sum = (f: (n: number) => { done: number; total: number }) =>
    UNITS.reduce(
      (a, u) => {
        const c = f(u.unit);
        return { done: a.done + c.done, total: a.total + c.total };
      },
      { done: 0, total: 0 },
    );
  const words = sum((n) => wordCount(n, progress));
  const lessons = sum((n) => exerciseCount(n, progress));

  return (
    <View style={{ flex: 1, backgroundColor: C.page, padding: 16, gap: 14 }}>
      <Text style={[s.p, { color: C.muted }]}>30 dars · A1 dan A2 gacha · audio va mashqlar bilan</Text>
      <Section
        href="/vocabulary"
        icon="albums-outline"
        title="Lugʻat"
        sub="Soʻz kartochkalari · A1, A2"
        line={`Oʻrganildi: ${words.done} / ${words.total} soʻz`}
        {...words}
      />
      <Section
        href="/education"
        icon="school-outline"
        title="Taʼlim"
        sub="Matnlar, grammatika, mashqlar · A1, A2"
        line={`Bajarildi: ${lessons.done} / ${lessons.total} mashq`}
        {...lessons}
      />
    </View>
  );
}

function Section({ href, icon, title, sub, line, done, total }: {
  href: Href; icon: IconName; title: string; sub: string; line: string; done: number; total: number;
}) {
  return (
    <Link href={href} asChild>
      <Pressable accessibilityRole="button">
        <Card style={{ padding: 20, gap: 12 }}>
          <View style={{ flexDirection: 'row', alignItems: 'center', gap: 14 }}>
            <View style={{ width: 52, height: 52, borderRadius: 14, backgroundColor: C.tealSoft, alignItems: 'center', justifyContent: 'center' }}>
              <Ionicons name={icon} size={28} color={C.teal} />
            </View>
            <View style={{ flex: 1 }}>
              <Text style={{ color: C.ink, fontSize: 22, fontWeight: '800' }}>{title}</Text>
              <Text style={s.uz}>{sub}</Text>
            </View>
            <Ionicons name="chevron-forward" size={22} color={C.muted} />
          </View>
          <View style={{ height: 6, backgroundColor: C.line, borderRadius: 3 }}>
            <View style={{ height: 6, borderRadius: 3, backgroundColor: C.coral, width: `${total ? (done / total) * 100 : 0}%` }} />
          </View>
          <Text style={{ color: C.muted, fontSize: 13 }}>{line}</Text>
        </Card>
      </Pressable>
    </Link>
  );
}
