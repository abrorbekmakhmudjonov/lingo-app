import Ionicons from '@expo/vector-icons/Ionicons';
import { Stack, useLocalSearchParams } from 'expo-router';
import { useMemo, useState } from 'react';
import { Pressable, Text, View } from 'react-native';

import { Bar, Btn, C, Screen, s, type IconName } from '@/components/ui';
import { getUnit } from '@/course/data';
import { useProgress } from '@/course/progress';

/**
 * Flashcards: German side first, tap to flip. "Bilmayman" and "Ishonchim yoʻq" keep the card
 * in the deck for later, "Bilaman" marks it learned.
 */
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
  const learned = total - deck.length;

  const next = (knowIt: boolean) => {
    if (!w) return;
    setFlipped(false);
    if (knowIt) setKnown(w.id, true);
    else setI((v) => v + 1);
  };

  return (
    <Screen>
      <Stack.Screen options={{ title: 'Soʻz kartochkalari' }} />
      <View style={{ alignSelf: 'flex-end', backgroundColor: C.tealSoft, borderRadius: 10, paddingHorizontal: 10, paddingVertical: 4, marginBottom: 12 }}>
        <Text style={{ color: C.ink, fontWeight: '800' }}>
          {Math.min(learned + 1, total)} / {total}
        </Text>
      </View>
      {w ? (
        <>
          <Pressable onPress={() => setFlipped((f) => !f)} accessibilityRole="button" accessibilityHint="Kartochkani aylantirish">
            <View
              style={{
                minHeight: 260,
                backgroundColor: C.card,
                borderRadius: 24,
                borderWidth: 1,
                borderColor: C.line,
                alignItems: 'center',
                justifyContent: 'center',
                padding: 24,
                shadowColor: '#3B2FA0',
                shadowOpacity: 0.08,
                shadowRadius: 16,
                shadowOffset: { width: 0, height: 6 },
                elevation: 2,
              }}
            >
              <Text style={{ color: C.ink, fontSize: 34, fontWeight: '800', textAlign: 'center' }}>{w.de}</Text>
              {flipped ? (
                <View style={{ marginTop: 12, alignItems: 'center' }}>
                  <Text style={{ color: C.teal, fontSize: 20, fontWeight: '700', textAlign: 'center' }}>({w.uz})</Text>
                  <Text style={[s.de, { marginTop: 16, textAlign: 'center', fontSize: 15 }]}>{w.ex_de}</Text>
                  <Text style={[s.uz, { textAlign: 'center' }]}>{w.ex_uz}</Text>
                </View>
              ) : (
                <Text style={[s.uz, { marginTop: 14 }]}>Bosing — tarjimasi</Text>
              )}
            </View>
          </Pressable>
          <View style={{ flexDirection: 'row', justifyContent: 'space-around', marginTop: 22 }}>
            <Choice icon="close" color={C.bad} bg={C.badSoft} label="Bilmayman" onPress={() => next(false)} />
            <Choice icon="help" color={C.coral} bg={C.coralSoft} label="Ishonchim yoʻq" onPress={() => next(false)} />
            <Choice icon="checkmark" color="#fff" bg={C.good} label="Bilaman" onPress={() => next(true)} />
          </View>
        </>
      ) : (
        <View style={{ backgroundColor: C.card, borderRadius: 24, borderWidth: 1, borderColor: C.line, alignItems: 'center', padding: 28 }}>
          <Text style={{ fontSize: 34 }}>🎉</Text>
          <Text style={{ color: C.good, fontSize: 18, fontWeight: '800', marginTop: 6 }}>Barcha soʻzlar oʻrganildi!</Text>
        </View>
      )}

      <View style={{ flexDirection: 'row', alignItems: 'center', gap: 12, marginTop: 24 }}>
        <View style={{ flex: 1 }}>
          <Bar value={total ? learned / total : 0} height={8} />
        </View>
        <Text style={{ color: C.teal, fontWeight: '800' }}>{total ? Math.round((learned / total) * 100) : 0}%</Text>
      </View>

      <View style={{ marginTop: 22, gap: 10 }}>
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

function Choice({ icon, color, bg, label, onPress }: { icon: IconName; color: string; bg: string; label: string; onPress: () => void }) {
  return (
    <Pressable onPress={onPress} accessibilityRole="button" accessibilityLabel={label} style={({ pressed }) => ({ alignItems: 'center', gap: 8, width: 96, opacity: pressed ? 0.7 : 1 })}>
      <View style={{ width: 62, height: 62, borderRadius: 31, backgroundColor: bg, alignItems: 'center', justifyContent: 'center' }}>
        <Ionicons name={icon} size={32} color={color} />
      </View>
      <Text style={{ color: C.ink, fontSize: 13, fontWeight: '600', textAlign: 'center' }}>{label}</Text>
    </Pressable>
  );
}
