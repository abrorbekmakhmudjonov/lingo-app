import { Stack, useLocalSearchParams } from 'expo-router';
import { Text, View } from 'react-native';

import { C, Card, Screen, s } from '@/components/ui';
import { getUnit } from '@/course/data';
import type { Grammar } from '@/course/types';

function Table({ table }: { table: Grammar['table'] }) {
  const header = Array.isArray(table.header) ? table.header : null;
  const rows = Array.isArray(table.rows) ? table.rows : [];
  if (!header && !rows.length) return null;
  const cell = (text: string, k: number, head = false) => (
    <Text key={k} style={{ flex: 1, padding: 6, fontSize: 15, color: head ? '#fff' : C.ink, fontWeight: head || k === 0 ? '700' : '400' }}>
      {text}
    </Text>
  );
  return (
    <View style={{ borderRadius: 8, overflow: 'hidden', borderWidth: 1, borderColor: C.line, marginTop: 10 }}>
      {header ? <View style={{ flexDirection: 'row', backgroundColor: C.teal }}>{header.map((h, k) => cell(h, k, true))}</View> : null}
      {rows.map((r, i) => (
        <View key={i} style={{ flexDirection: 'row', backgroundColor: i % 2 ? '#fff' : C.card }}>
          {r.map((c, k) => cell(c, k))}
        </View>
      ))}
    </View>
  );
}

export default function GrammarScreen() {
  const n = Number(useLocalSearchParams<{ n: string }>().n);
  const u = getUnit(n);
  return (
    <Screen>
      <Stack.Screen options={{ title: 'Grammatika' }} />
      {u.grammar.map((g) => (
        <Card key={g.title_uz}>
          <Text style={{ color: C.ink, fontSize: 18, fontWeight: '800', marginBottom: 6 }}>{g.title_uz}</Text>
          <Text style={s.p}>{g.explanation_uz}</Text>
          <Table table={g.table} />
        </Card>
      ))}
    </Screen>
  );
}
