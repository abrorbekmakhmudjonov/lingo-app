import { Image } from 'expo-image';
import { Link } from 'expo-router';
import { Pressable, Text, View } from 'react-native';

import { C, Card, H, Screen, s } from '@/components/ui';
import { ART, UNITS, getUnit } from '@/course/data';
import { isComplete, useProgress } from '@/course/progress';

export default function Units() {
  const progress = useProgress();
  return (
    <Screen>
      <Text style={[s.p, { color: C.muted }]}>30 dars · A1 dan A2 gacha · audio va mashqlar bilan</Text>
      {(['A1', 'A2'] as const).map((level) => (
        <View key={level}>
          <H kicker={level === 'A1' ? 'Boshlangʻich' : 'Davomi'}>{level}</H>
          {UNITS.filter((u) => u.level === level).map((u) => {
            const ex = getUnit(u.unit).exercises;
            const finished = ex.filter((x) => isComplete(x, progress)).length;
            return (
              <Link key={u.unit} href={`/unit/${u.unit}`} asChild>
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
                        <View style={{ height: 4, borderRadius: 2, backgroundColor: C.coral, width: `${(finished / ex.length) * 100}%` }} />
                      </View>
                    </View>
                    <Text style={{ color: C.muted, fontSize: 12 }}>
                      {finished}/{ex.length}
                    </Text>
                  </Card>
                </Pressable>
              </Link>
            );
          })}
        </View>
      ))}
    </Screen>
  );
}
