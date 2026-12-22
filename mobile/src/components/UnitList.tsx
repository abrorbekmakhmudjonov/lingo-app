import { Image } from 'expo-image';
import { Link, type Href } from 'expo-router';
import { Pressable, Text, View } from 'react-native';

import { C, Card, H, s } from '@/components/ui';
import { ART, UNITS } from '@/course/data';
import type { UnitSummary } from '@/course/types';

export const LEVELS = [
  { level: 'A1', kicker: 'Boshlangʻich' },
  { level: 'A2', kicker: 'Davomi' },
] as const;

/** All units, A1 then A2 in one column. `href` and `count` decide where a unit leads and what its bar shows. */
export function UnitList({
  href,
  count,
}: {
  href: (u: UnitSummary) => Href;
  count: (u: UnitSummary) => { done: number; total: number };
}) {
  return (
    <>
      {LEVELS.map(({ level, kicker }) => (
        <View key={level}>
          <H kicker={kicker}>{level}</H>
          {UNITS.filter((u) => u.level === level).map((u) => {
            const { done, total } = count(u);
            return (
              <Link key={u.unit} href={href(u)} asChild>
                <Pressable>
                  <Card style={{ flexDirection: 'row', alignItems: 'center', gap: 14 }}>
                    <View>
                      {ART[u.unit] ? (
                        <Image source={ART[u.unit]} style={{ width: 72, height: 48, borderRadius: 8 }} contentFit="cover" accessible={false} />
                      ) : (
                        <View style={{ width: 72, height: 48, borderRadius: 8, backgroundColor: C.tealSoft }} />
                      )}
                      <View style={{ position: 'absolute', left: -6, top: -6, minWidth: 24, height: 24, borderRadius: 12, backgroundColor: C.teal, alignItems: 'center', justifyContent: 'center', paddingHorizontal: 4 }}>
                        <Text style={{ color: '#fff', fontWeight: '800', fontSize: 12 }}>{u.unit}</Text>
                      </View>
                    </View>
                    <View style={{ flex: 1 }}>
                      <Text style={{ color: C.ink, fontSize: 17, fontWeight: '800' }}>{u.title_de}</Text>
                      <Text style={s.uz}>{u.title_uz}</Text>
                      <View style={{ height: 4, backgroundColor: C.line, borderRadius: 2, marginTop: 8 }}>
                        <View style={{ height: 4, borderRadius: 2, backgroundColor: C.coral, width: `${total ? (done / total) * 100 : 0}%` }} />
                      </View>
                    </View>
                    <Text style={{ color: C.muted, fontSize: 12 }}>
                      {done}/{total}
                    </Text>
                  </Card>
                </Pressable>
              </Link>
            );
          })}
        </View>
      ))}
    </>
  );
}
