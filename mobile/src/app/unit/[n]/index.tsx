import Ionicons from '@expo/vector-icons/Ionicons';
import { Image } from 'expo-image';
import { Link, Stack, useLocalSearchParams, type Href } from 'expo-router';
import { Pressable, Text, View } from 'react-native';

import { C, Card, H, Screen, s, type IconName } from '@/components/ui';
import { ART, getUnit } from '@/course/data';
import { useProgress } from '@/course/progress';

function Row({ href, icon, title, sub, done }: { href: Href; icon: IconName; title: string; sub?: string; done?: boolean }) {
  return (
    <Link href={href} asChild>
      <Pressable>
        <Card style={{ flexDirection: 'row', alignItems: 'center', gap: 12 }}>
          <Ionicons name={icon} size={22} color={C.teal} />
          <View style={{ flex: 1 }}>
            <Text style={{ color: C.ink, fontSize: 16, fontWeight: '700' }}>{title}</Text>
            {sub ? <Text style={s.uz}>{sub}</Text> : null}
          </View>
          {done ? <Ionicons name="checkmark-circle" size={22} color={C.good} /> : <Ionicons name="chevron-forward" size={20} color={C.muted} />}
        </Card>
      </Pressable>
    </Link>
  );
}

export default function UnitScreen() {
  const n = Number(useLocalSearchParams<{ n: string }>().n);
  const u = getUnit(n);
  const { done, known } = useProgress();
  const learned = u.words.filter((w) => w.core && known[w.id]).length;
  const core = u.words.filter((w) => w.core).length;
  const sections: [string, typeof u.exercises][] = [
    ['Matnlar boʻyicha', u.exercises.filter((x) => x.section === 'texts')],
    ['telc mashqlari', u.exercises.filter((x) => x.section === 'telc')],
    ['Qoʻshimcha', u.exercises.filter((x) => x.section === 'extra')],
  ];
  return (
    <Screen>
      <Stack.Screen options={{ title: `${n}-dars` }} />
      {ART[n] ? (
        <Image source={ART[n]} style={{ width: '100%', aspectRatio: 3 / 2, borderRadius: 12, marginBottom: 14 }} contentFit="cover" accessible={false} />
      ) : null}
      <Text style={s.kicker}>
        {n}-dars · {u.level}
      </Text>
      <Text style={{ color: C.ink, fontSize: 34, fontWeight: '800', marginTop: 4 }}>{u.title_de}</Text>
      <Text style={[s.uz, { fontSize: 16, marginBottom: 12 }]}>{u.title_uz}</Text>
      <Text style={s.p}>{u.intro_uz}</Text>
      <Card style={{ marginTop: 12 }}>
        <Text style={[s.kicker, { marginBottom: 6 }]}>Bu darsda men …</Text>
        {u.can_do_uz.map((c) => (
          <View key={c} style={{ flexDirection: 'row', gap: 8, paddingVertical: 3 }}>
            <Ionicons name="checkmark" size={18} color={C.coral} />
            <Text style={[s.p, { flex: 1 }]}>{c}</Text>
          </View>
        ))}
      </Card>

      <H kicker="A">Matnlar</H>
      {u.texts.map((t, i) => (
        <Row
          key={t.id}
          href={`/unit/${n}/text/${t.id}`}
          icon={t.audio ? 'headset' : 'document-text'}
          title={`${n}.${i + 1} ${t.title_de}`}
          sub={t.title_uz}
        />
      ))}

      <H kicker="B">Grammatika</H>
      <Row href={`/unit/${n}/grammar`} icon="git-branch" title="Grammatika" sub={u.grammar_uz} />

      <H kicker="C">Mashqlar</H>
      {sections.map(([label, list]) =>
        list.length ? (
          <View key={label}>
            <Text style={[s.uz, { marginBottom: 6, fontWeight: '700' }]}>{label}</Text>
            {list.map((x) => (
              <Row
                key={x.id}
                href={`/unit/${n}/exercise/${x.id}`}
                icon={x.audio ? 'headset' : 'create'}
                title={`Mashq ${x.number}`}
                sub={x.instruction_uz}
                done={!!done[x.id]}
              />
            ))}
          </View>
        ) : null,
      )}

      <H kicker="D">Soʻzlar</H>
      <Row href={`/unit/${n}/words`} icon="albums" title="Soʻz kartochkalari" sub={`${learned} / ${core} asosiy soʻz oʻrganildi`} />
    </Screen>
  );
}
