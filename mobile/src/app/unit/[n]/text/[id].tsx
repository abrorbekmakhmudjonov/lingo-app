import { Stack, useLocalSearchParams } from 'expo-router';
import { useState } from 'react';
import { Pressable, Text, View } from 'react-native';

import { AudioBar, Btn, C, Card, Screen, s } from '@/components/ui';
import { getUnit } from '@/course/data';
import type { Line } from '@/course/types';

function LineView({ line, showUz }: { line: Line; showUz: boolean }) {
  const [open, setOpen] = useState(false);
  return (
    <Pressable onPress={() => setOpen((o) => !o)} style={{ paddingVertical: 7, borderBottomWidth: 1, borderBottomColor: C.line }}>
      <Text style={s.de}>
        {line.speaker ? <Text style={{ fontWeight: '800', color: C.teal }}>{line.speaker}: </Text> : null}
        {line.de}
      </Text>
      {showUz || open ? <Text style={s.uz}>{line.uz}</Text> : null}
    </Pressable>
  );
}

export default function TextScreen() {
  const { n, id } = useLocalSearchParams<{ n: string; id: string }>();
  const u = getUnit(Number(n));
  const i = u.texts.findIndex((t) => t.id === id);
  const t = u.texts[i];
  const [showUz, setShowUz] = useState(false);
  if (!t) return null;
  return (
    <Screen>
      <Stack.Screen options={{ title: `${n}.${i + 1}` }} />
      <Text style={{ color: C.ink, fontSize: 24, fontWeight: '800' }}>{t.title_de}</Text>
      <Text style={[s.uz, { marginBottom: 8 }]}>{t.title_uz}</Text>
      <Text style={[s.p, { color: C.muted, fontStyle: 'italic', marginBottom: 12 }]}>{t.situation_uz}</Text>
      {t.audio ? <AudioBar id={t.audio} /> : null}
      <Card>
        {[...t.lines, ...t.body].map((l, k) => (
          <LineView key={k} line={l} showUz={showUz} />
        ))}
        {t.form ? (
          <View style={{ marginTop: 10 }}>
            <Text style={[s.kicker, { marginBottom: 6 }]}>{t.form.title}</Text>
            {t.form.fields.map((f) => (
              <View key={f.label} style={{ flexDirection: 'row', paddingVertical: 4 }}>
                <Text style={[s.uz, { width: 130 }]}>{f.label}</Text>
                <Text style={s.de}>{f.value}</Text>
              </View>
            ))}
          </View>
        ) : null}
      </Card>
      <Text style={[s.uz, { marginBottom: 10 }]}>Gapga bosing — tarjimasi chiqadi.</Text>
      <Btn kind="ghost" icon="language" title={showUz ? 'Tarjimani yashirish' : 'Hammasini tarjima qilish'} onPress={() => setShowUz((v) => !v)} />
      {t.glossary.length ? (
        <Card style={{ marginTop: 14 }}>
          <Text style={[s.kicker, { marginBottom: 6 }]}>Lugʻat</Text>
          {t.glossary.map((g) => (
            <View key={g.de} style={{ flexDirection: 'row', gap: 10, paddingVertical: 3 }}>
              <Text style={[s.de, { flex: 1, fontSize: 15 }]}>{g.de}</Text>
              <Text style={[s.uz, { flex: 1 }]}>{g.uz}</Text>
            </View>
          ))}
        </Card>
      ) : null}
    </Screen>
  );
}
