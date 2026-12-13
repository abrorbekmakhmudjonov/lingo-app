import { Stack, useLocalSearchParams } from 'expo-router';
import { useMemo, useState } from 'react';
import { Pressable, Text, View } from 'react-native';

import { Btn, C, Card, Screen, s } from '@/components/ui';
import { getUnit } from '@/course/data';
import { useProgress } from '@/course/progress';

/** Flashcards: German side first, tap to flip, then "I know it" or "Again". */
export default function WordsScreen() {
  const n = Number(useLocalSearchParams<{ n: string }>().n);
  const u = getUnit(n);
  const { known, setKnown } = useProgress();
  const [withExtra, setWithExtra] = useState(false);
  const deck = useMemo(() => u.words.filter((w) => (withExtra || w.core) && !known[w.id]), [u, withExtra, known]);
  const [i, setI] = useState(0);
  const [flipped, setFlipped] = useState(false);
  const w = deck.length ? deck[i % deck.length] : null;
  const total = u.words.filter((x) => withExtra || x.core).length;

  const next = (knowIt: boolean) => {
    if (!w) return;
    setFlipped(false);
    if (knowIt) setKnown(w.id, true);
    else setI((v) => v + 1);
  };

  return (
    <Screen>
      <Stack.Screen options={{ title: 'Soʻzlar' }} />
      <Text style={[s.uz, { marginBottom: 10 }]}>
        Oʻrganildi: {total - deck.length} / {total}
      </Text>
      {w ? (
        <>
          <Pressable onPress={() => setFlipped((f) => !f)}>
            <Card style={{ minHeight: 220, alignItems: 'center', justifyContent: 'center', padding: 24 }}>
              <Text style={{ color: C.ink, fontSize: 28, fontWeight: '800', textAlign: 'center' }}>{w.de}</Text>
              {flipped ? (
                <View style={{ marginTop: 14, alignItems: 'center' }}>
                  <Text style={{ color: C.coral, fontSize: 20, fontWeight: '700', textAlign: 'center' }}>{w.uz}</Text>
                  <Text style={[s.de, { marginTop: 14, textAlign: 'center', fontSize: 15 }]}>{w.ex_de}</Text>
                  <Text style={[s.uz, { textAlign: 'center' }]}>{w.ex_uz}</Text>
                </View>
              ) : (
                <Text style={[s.uz, { marginTop: 14 }]}>Bosing — tarjimasi</Text>
              )}
            </Card>
          </Pressable>
          <View style={{ flexDirection: 'row', gap: 10 }}>
            <View style={{ flex: 1 }}>
              <Btn kind="ghost" icon="refresh" title="Yana" onPress={() => next(false)} />
            </View>
            <View style={{ flex: 1 }}>
              <Btn icon="checkmark" title="Bilaman" onPress={() => next(true)} />
            </View>
          </View>
        </>
      ) : (
        <Card style={{ alignItems: 'center', padding: 24 }}>
          <Text style={{ color: C.good, fontSize: 18, fontWeight: '800' }}>Barcha soʻzlar oʻrganildi!</Text>
        </Card>
      )}
      <View style={{ marginTop: 18, gap: 10 }}>
        <Btn
          kind="ghost"
          title={withExtra ? 'Faqat asosiy soʻzlar' : 'Qoʻshimcha soʻzlarni ham qoʻshish'}
          onPress={() => {
            setWithExtra((v) => !v);
            setI(0);
          }}
        />
        <Btn
          kind="ghost"
          icon="reload"
          title="Qaytadan boshlash"
          onPress={() => {
            u.words.forEach((x) => setKnown(x.id, false));
            setI(0);
          }}
        />
      </View>
    </Screen>
  );
}
