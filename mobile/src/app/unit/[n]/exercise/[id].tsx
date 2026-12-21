import Ionicons from '@expo/vector-icons/Ionicons';
import { Link, Stack, router, useLocalSearchParams } from 'expo-router';
import { useCallback, useEffect, useMemo, useRef, useState, type ReactNode } from 'react';
import { Pressable, Text, TextInput, View } from 'react-native';

import { AudioBar, Btn, C, Card, Screen, s } from '@/components/ui';
import { getUnit } from '@/course/data';
import { useProgress, type Score } from '@/course/progress';
import type { Exercise } from '@/course/types';

type Of<T extends Exercise['type']> = Extract<Exercise, { type: T }>;
/** Each exercise tells the screen how many answers are right right now (out of how many). */
type Report = (correct: number, total: number) => void;
type Props<T extends Exercise['type']> = { x: Of<T>; checked: boolean; report: Report };

function useReport(report: Report, correct: number, total: number) {
  useEffect(() => report(correct, total), [report, correct, total]);
}

/** Same order every time for the same exercise (a shuffle that does not jump on re-render). */
function shuffled<T>(list: T[], seed: string): T[] {
  let h = 0;
  for (const ch of seed) h = (h * 31 + ch.charCodeAt(0)) >>> 0;
  const a = [...list];
  for (let i = a.length - 1; i > 0; i--) {
    h = (h * 1103515245 + 12345) >>> 0;
    const j = h % (i + 1);
    [a[i], a[j]] = [a[j], a[i]];
  }
  return a;
}

const norm = (t: string) => t.trim().replace(/\s+/g, ' ').replace(/[.!?]$/, '').toLowerCase();
/** For built sentences: the word chips carry no punctuation, so commas, dots etc. do not count. */
const normWords = (t: string) => norm(t.replace(/[.,!?;:]/g, ' '));
/** A gap answer for several blanks is written "stehe … auf": one part per blank. */
const gapParts = (answer: string) => answer.split('…').map((p) => p.trim());

function Chip({ label, on, state, onPress }: { label: string; on?: boolean; state?: 'good' | 'bad'; onPress?: () => void }) {
  const bg = state === 'good' ? C.goodSoft : state === 'bad' ? C.badSoft : on ? C.tealSoft : '#fff';
  const border = state === 'good' ? C.good : state === 'bad' ? C.bad : on ? C.teal : C.line;
  return (
    <Pressable onPress={onPress} disabled={!onPress} style={[s.chip, { backgroundColor: bg, borderColor: border }]}>
      <Text style={s.chipText}>{label}</Text>
    </Pressable>
  );
}

function Item({ children, n }: { children: ReactNode; n: number }) {
  return (
    <Card>
      <Text style={[s.uz, { marginBottom: 4 }]}>{n}.</Text>
      {children}
    </Card>
  );
}

const Row = ({ children }: { children: ReactNode }) => <View style={{ flexDirection: 'row', flexWrap: 'wrap', gap: 8, marginTop: 8 }}>{children}</View>;

function TrueFalse({ x, checked, report }: Props<'true_false'>) {
  const [a, setA] = useState<Record<number, boolean>>({});
  useReport(report, x.items.filter((it, i) => a[i] === it.answer).length, x.items.length);
  return x.items.map((it, i) => (
    <Item key={i} n={i + 1}>
      <Text style={s.de}>{it.de}</Text>
      <Row>
        {[true, false].map((v) => (
          <Chip
            key={String(v)}
            label={v ? 'Richtig' : 'Falsch'}
            on={a[i] === v}
            state={checked && a[i] === v ? (v === it.answer ? 'good' : 'bad') : checked && v === it.answer ? 'good' : undefined}
            onPress={checked ? undefined : () => setA({ ...a, [i]: v })}
          />
        ))}
      </Row>
    </Item>
  ));
}

function Choice({ x, checked, report }: Props<'choice'>) {
  const [a, setA] = useState<Record<number, string>>({});
  useReport(report, x.items.filter((it, i) => a[i] === it.answer).length, x.items.length);
  return x.items.map((it, i) => (
    <Item key={i} n={i + 1}>
      <Text style={s.de}>{it.de.replace('___', a[i] ? `[${a[i]}]` : '___')}</Text>
      <Row>
        {it.options.map((o) => (
          <Chip
            key={o}
            label={o}
            on={a[i] === o}
            state={checked && o === it.answer ? 'good' : checked && a[i] === o ? 'bad' : undefined}
            onPress={checked ? undefined : () => setA({ ...a, [i]: o })}
          />
        ))}
      </Row>
    </Item>
  ));
}

/**
 * Gap sentences may have one or more blanks ("Ich ___ um sechs Uhr ___."): one box per blank.
 * The item counts as right only when every box is right.
 */
function Gap({ x, checked, report }: Props<'gap'>) {
  const [a, setA] = useState<Record<string, string>>({});
  const items = useMemo(
    () =>
      x.items.map((it) => {
        const pieces = it.de.split('___');
        const blanks = pieces.length - 1;
        const parts = blanks > 1 ? gapParts(it.answer) : [it.answer];
        return { it, pieces, parts };
      }),
    [x],
  );
  const boxOk = (i: number, b: number) => norm(a[`${i}-${b}`] ?? '') === norm(items[i].parts[b] ?? '');
  const itemOk = (i: number) => items[i].parts.every((_, b) => boxOk(i, b));
  useReport(report, items.filter((_, i) => itemOk(i)).length, items.length);
  return items.map(({ it, pieces }, i) => {
    const ok = itemOk(i);
    return (
      <Item key={i} n={i + 1}>
        <View style={{ flexDirection: 'row', flexWrap: 'wrap', alignItems: 'center', gap: 6 }}>
          {pieces.map((piece, b) => (
            <View key={b} style={{ flexDirection: 'row', alignItems: 'center', gap: 6 }}>
              {piece ? <Text style={s.de}>{piece.trim()}</Text> : null}
              {b < pieces.length - 1 ? (
                <TextInput
                  value={a[`${i}-${b}`] ?? ''}
                  onChangeText={(v) => setA({ ...a, [`${i}-${b}`]: v })}
                  editable={!checked}
                  autoCapitalize="none"
                  autoCorrect={false}
                  style={{
                    minWidth: pieces.length > 2 ? 80 : 110,
                    borderBottomWidth: 2,
                    borderColor: checked ? (boxOk(i, b) ? C.good : C.bad) : C.teal,
                    fontSize: 17,
                    paddingVertical: 2,
                    color: C.ink,
                  }}
                />
              ) : null}
            </View>
          ))}
        </View>
        {checked && !ok ? <Text style={{ color: C.good, marginTop: 6, fontWeight: '700' }}>{it.answer}</Text> : null}
      </Item>
    );
  });
}

function OrderItem({
  words,
  answer,
  n,
  checked,
  seed,
  onOk,
}: {
  words: string[];
  answer: string;
  n: number;
  checked: boolean;
  seed: string;
  onOk: (n: number, ok: boolean) => void;
}) {
  const pool = useMemo(() => shuffled(words.map((w, k) => ({ w, k })), seed), [words, seed]);
  const [picked, setPicked] = useState<number[]>([]);
  const built = picked.map((k) => words[k]).join(' ');
  const ok = normWords(built) === normWords(answer);
  useEffect(() => onOk(n, ok), [onOk, n, ok]);
  return (
    <Item n={n}>
      <View style={{ minHeight: 30, borderBottomWidth: 2, borderColor: checked ? (ok ? C.good : C.bad) : C.line, paddingBottom: 4 }}>
        <Text style={s.de}>{built || ' '}</Text>
      </View>
      <Row>
        {pool.map(({ w, k }) =>
          picked.includes(k) ? null : <Chip key={k} label={w} onPress={checked ? undefined : () => setPicked([...picked, k])} />,
        )}
        {picked.length && !checked ? (
          <Pressable onPress={() => setPicked([])} style={{ padding: 8 }}>
            <Ionicons name="backspace" size={22} color={C.muted} />
          </Pressable>
        ) : null}
      </Row>
      {checked && !ok ? <Text style={{ color: C.good, marginTop: 6, fontWeight: '700' }}>{answer}</Text> : null}
    </Item>
  );
}

function Order({ x, checked, report }: Props<'order'>) {
  const [oks, setOks] = useState<Record<number, boolean>>({});
  const onOk = useCallback((n: number, ok: boolean) => setOks((o) => (o[n] === ok ? o : { ...o, [n]: ok })), []);
  useReport(report, Object.values(oks).filter(Boolean).length, x.items.length);
  return x.items.map((it, i) => (
    <OrderItem key={i} n={i + 1} words={it.words} answer={it.answer} checked={checked} seed={`${x.id}-${i}`} onOk={onOk} />
  ));
}

function Match({ x, checked, report }: Props<'match'>) {
  const rights = useMemo(() => shuffled(x.pairs.map((p) => p.right), x.id), [x]);
  const [a, setA] = useState<Record<number, string>>({});
  useReport(report, x.pairs.filter((p, i) => a[i] === p.right).length, x.pairs.length);
  return x.pairs.map((p, i) => (
    <Item key={i} n={i + 1}>
      <Text style={[s.de, { fontWeight: '700' }]}>{p.left}</Text>
      <Row>
        {rights.map((r) => (
          <Chip
            key={r}
            label={r}
            on={a[i] === r}
            state={checked && r === p.right ? 'good' : checked && a[i] === r ? 'bad' : undefined}
            onPress={checked ? undefined : () => setA({ ...a, [i]: r })}
          />
        ))}
      </Row>
    </Item>
  ));
}

function Sort({ x, checked, report }: Props<'sort'>) {
  const groups = Object.keys(x.groups);
  const items = useMemo(() => shuffled(groups.flatMap((g) => x.groups[g].map((t) => ({ t, g }))), x.id), [x]);
  const [a, setA] = useState<Record<string, string>>({});
  useReport(report, items.filter(({ t, g }) => a[t] === g).length, items.length);
  return items.map(({ t, g }, i) => (
    <Item key={t} n={i + 1}>
      <Text style={s.de}>{t}</Text>
      <Row>
        {groups.map((name) => (
          <Chip
            key={name}
            label={name}
            on={a[t] === name}
            state={checked && name === g ? 'good' : checked && a[t] === name ? 'bad' : undefined}
            onPress={checked ? undefined : () => setA({ ...a, [t]: name })}
          />
        ))}
      </Row>
    </Item>
  ));
}

/** Speaking and writing tasks: cues, a place to write, then the model answer. */
function Open({ x, checked }: Omit<Props<'speak' | 'write'>, 'report'>) {
  const [text, setText] = useState('');
  return (
    <>
      {x.cues?.length ? (
        <Card>
          <Text style={[s.kicker, { marginBottom: 6 }]}>Tayanch soʻzlar</Text>
          <Row>
            {x.cues.map((c) => (
              <Chip key={c} label={c} />
            ))}
          </Row>
        </Card>
      ) : null}
      {x.type === 'write' ? (
        <Card>
          <TextInput
            multiline
            value={text}
            onChangeText={setText}
            placeholder="Shu yerga yozing…"
            placeholderTextColor={C.muted}
            style={{ minHeight: 140, fontSize: 16, color: C.ink, textAlignVertical: 'top' }}
          />
        </Card>
      ) : (
        <Text style={[s.uz, { marginBottom: 10 }]}>Ovoz chiqarib gapiring, keyin namunani koʻring.</Text>
      )}
      {checked && x.model_de ? (
        <Card style={{ backgroundColor: C.goodSoft, borderColor: C.good }}>
          <Text style={[s.kicker, { color: C.good, marginBottom: 6 }]}>Namuna</Text>
          <Text style={s.de}>{x.model_de}</Text>
          {x.model_uz ? <Text style={[s.uz, { marginTop: 8 }]}>{x.model_uz}</Text> : null}
        </Card>
      ) : null}
    </>
  );
}

function Form({ x, checked, report }: Props<'form'>) {
  const [a, setA] = useState<Record<string, string>>({});
  const asked = x.fields.filter((f) => !f.given);
  useReport(report, asked.filter((f) => norm(a[f.label] ?? '') === norm(f.value)).length, asked.length);
  return (
    <>
      {x.source_de ? (
        <Card>
          <Text style={s.de}>{x.source_de}</Text>
          {x.glossary?.map((g) => (
            <Text key={g.de} style={[s.uz, { marginTop: 4 }]}>
              {g.de} — {g.uz}
            </Text>
          ))}
        </Card>
      ) : null}
      <Card>
        {x.fields.map((f) => {
          const ok = norm(a[f.label] ?? '') === norm(f.value);
          return (
            <View key={f.label} style={{ paddingVertical: 6 }}>
              <Text style={s.uz}>{f.label}</Text>
              {f.given ? (
                <Text style={s.de}>{f.value}</Text>
              ) : (
                <>
                  <TextInput
                    value={a[f.label] ?? ''}
                    onChangeText={(v) => setA({ ...a, [f.label]: v })}
                    editable={!checked}
                    style={{ borderBottomWidth: 2, borderColor: checked ? (ok ? C.good : C.bad) : C.teal, fontSize: 17, color: C.ink, paddingVertical: 2 }}
                  />
                  {checked && !ok ? <Text style={{ color: C.good, fontWeight: '700' }}>{f.value}</Text> : null}
                </>
              )}
            </View>
          );
        })}
      </Card>
    </>
  );
}

function Body({ x, checked, report }: { x: Exercise; checked: boolean; report: Report }) {
  switch (x.type) {
    case 'true_false':
      return <TrueFalse x={x} checked={checked} report={report} />;
    case 'choice':
      return <Choice x={x} checked={checked} report={report} />;
    case 'gap':
      return <Gap x={x} checked={checked} report={report} />;
    case 'order':
      return <Order x={x} checked={checked} report={report} />;
    case 'match':
      return <Match x={x} checked={checked} report={report} />;
    case 'sort':
      return <Sort x={x} checked={checked} report={report} />;
    case 'speak':
    case 'write':
      return <Open x={x} checked={checked} />;
    case 'form':
      return <Form x={x} checked={checked} report={report} />;
  }
}

/** Result shown after "Tekshirish": this attempt, the best attempt, and how many attempts. */
function ScoreCard({ score }: { score: Score }) {
  const pct = score.total ? Math.round((score.correct / score.total) * 100) : 0;
  const color = pct >= 80 ? C.good : pct >= 50 ? C.coral : C.bad;
  return (
    <Card style={{ borderColor: color, borderWidth: 1.5, alignItems: 'center' }}>
      <Text style={[s.kicker, { color }]}>Natija</Text>
      <Text style={{ color, fontSize: 34, fontWeight: '800', marginVertical: 2 }}>
        {score.correct} / {score.total}
      </Text>
      <Text style={s.uz}>
        {pct}% · eng yaxshisi: {score.best} / {score.total} · urinishlar: {score.tries}
      </Text>
      <Text style={[s.uz, { marginTop: 6, color: score.correct === score.total ? C.good : C.muted, fontWeight: '700' }]}>
        {score.correct === score.total
          ? 'Hammasi toʻgʻri — mashq bajarildi ✓'
          : 'Hammasi toʻgʻri boʻlganda mashq bajarilgan deb belgilanadi'}
      </Text>
    </Card>
  );
}

export default function ExerciseScreen() {
  const { n, id, r } = useLocalSearchParams<{ n: string; id: string; r?: string }>();
  const u = getUnit(Number(n));
  const k = u.exercises.findIndex((e) => e.id === id);
  const x = u.exercises[k];
  const nextEx = u.exercises[k + 1];
  const { markDone, saveScore, scores } = useProgress();
  const [checked, setChecked] = useState(false);
  // A new exercise or "Qaytadan" (new r) always starts unchecked and empty.
  useEffect(() => setChecked(false), [id, r]);
  const current = useRef({ correct: 0, total: 0 });
  const report = useCallback<Report>((correct, total) => {
    current.current = { correct, total };
  }, []);
  if (!x) return null;
  const saved = scores[x.id];
  const text = x.text ? u.texts.find((t) => t.id === x.text) : undefined;
  const open = x.type === 'speak' || x.type === 'write';
  return (
    <Screen>
      <Stack.Screen options={{ title: `Mashq ${x.number}` }} />
      {x.section === 'telc' ? <Text style={s.kicker}>telc</Text> : null}
      <Text style={[s.p, { fontWeight: '700', marginBottom: 10 }]}>{x.instruction_uz}</Text>
      {x.audio ? <AudioBar id={x.audio} /> : null}
      {text ? (
        <Link href={`/unit/${n}/text/${text.id}`} style={{ color: C.teal, fontWeight: '700', marginBottom: 10 }}>
          Matnni ochish: {text.title_de}
        </Link>
      ) : null}
      {!checked && saved && !open ? (
        <Text style={[s.uz, { marginBottom: 10 }]}>
          Oldingi natija: {saved.correct} / {saved.total} · eng yaxshisi: {saved.best} / {saved.total} · urinishlar: {saved.tries}
        </Text>
      ) : null}
      {/* key: a fresh exercise starts empty when "Next" or "Qaytadan" reuses this screen */}
      <Body key={`${x.id}-${r ?? ''}`} x={x} checked={checked} report={report} />
      {checked && saved && !open ? <ScoreCard score={saved} /> : null}
      <View style={{ gap: 10, marginTop: 8 }}>
        {!checked ? (
          <Btn
            icon={open ? 'eye' : 'checkmark-done'}
            title={open ? 'Namunani koʻrish' : 'Tekshirish'}
            onPress={() => {
              setChecked(true);
              if (open) markDone(x.id);
              else saveScore(x.id, current.current.correct, current.current.total);
            }}
          />
        ) : (
          <>
            <Btn kind="ghost" icon="refresh" title="Qaytadan" onPress={() => router.replace(`/unit/${n}/exercise/${x.id}?r=${Date.now()}`)} />
            {nextEx ? (
              <Btn icon="arrow-forward" title={`Keyingi: Mashq ${nextEx.number}`} onPress={() => router.replace(`/unit/${n}/exercise/${nextEx.id}`)} />
            ) : (
              <Btn icon="albums" title="Soʻzlarni takrorlash" onPress={() => router.replace(`/unit/${n}/words`)} />
            )}
          </>
        )}
      </View>
    </Screen>
  );
}
