import Ionicons from '@expo/vector-icons/Ionicons';
import { router } from 'expo-router';
import { Pressable, Text, View } from 'react-native';
import Svg, { Circle } from 'react-native-svg';

import { useAuth } from '@/auth/AuthProvider';
import { GradCard, TabScreen } from '@/components/Shell';
import { Bar, C } from '@/components/ui';
import { currentLevel, exerciseCount, levelUnits, sumCounts, todayWords, wordCount } from '@/course/counts';
import { UNITS } from '@/course/data';
import { useProgress } from '@/course/progress';

const DAILY_GOAL = 20;

/** Home: greeting, level card, daily goal, encouragement. */
export default function Home() {
  const p = useProgress();
  const { account } = useAuth();
  const level = currentLevel(p);
  const lv = sumCounts(levelUnits(level), (n) => exerciseCount(n, p));
  const today = todayWords(p);
  // Next unit with words still to learn, for "Hozir oʻrganish".
  const next = UNITS.find((u) => {
    const c = wordCount(u.unit, p);
    return c.done < c.total;
  });

  return (
    <TabScreen
      tab="home"
      right={<Ionicons name="notifications-outline" size={24} color={C.ink} />}
    >
      <Flag />
      <View style={{ gap: 4, marginBottom: 4 }}>
        <Text style={{ color: C.ink, fontSize: 30, fontWeight: '800' }}>{account ? `Salom, ${account.firstName}!` : 'Salom!'}</Text>
        <Text style={{ color: C.muted, fontSize: 15, lineHeight: 21 }}>Davom eting — nemis tili sizni kuchliroq qiladi! 💪</Text>
      </View>

      <GradCard>
        <Text style={{ color: '#E5E1FF', fontSize: 13 }}>Sizning darajangiz</Text>
        <View style={{ flexDirection: 'row', alignItems: 'center', gap: 16, marginTop: 2 }}>
          <Text style={{ color: '#fff', fontSize: 40, fontWeight: '800' }}>{level}</Text>
          <View style={{ flex: 1, gap: 8 }}>
            <Text style={{ color: '#fff', fontSize: 18, fontWeight: '800', textAlign: 'right' }}>
              {lv.total ? Math.round((lv.done / lv.total) * 100) : 0}%
            </Text>
            <Bar value={lv.total ? lv.done / lv.total : 0} color="#fff" track="rgba(255,255,255,0.3)" height={7} />
          </View>
        </View>
        <View style={{ flexDirection: 'row', justifyContent: 'space-between', marginTop: 8 }}>
          <Text style={{ color: '#E5E1FF', fontSize: 12 }}>Taraqqiyot</Text>
          <Text style={{ color: '#E5E1FF', fontSize: 12 }}>{lv.done} / {lv.total} mashq</Text>
        </View>
      </GradCard>

      <Text style={{ color: C.ink, fontSize: 18, fontWeight: '800', marginTop: 6 }}>Kunlik maqsad</Text>
      <View style={{ backgroundColor: C.card, borderRadius: 20, borderWidth: 1, borderColor: C.line, padding: 16, flexDirection: 'row', alignItems: 'center', gap: 12 }}>
        <View style={{ flex: 1, gap: 12 }}>
          <View style={{ flexDirection: 'row', alignItems: 'center', gap: 8 }}>
            <Ionicons name="locate" size={20} color={C.bad} />
            <Text style={{ color: C.ink, fontSize: 14, flex: 1 }}>Bugun {DAILY_GOAL} ta soʻz oʻrganing</Text>
          </View>
          <Pressable
            accessibilityRole="button"
            onPress={() => router.push(next ? `/unit/${next.unit}/words` : '/vocabulary')}
            style={({ pressed }) => ({ alignSelf: 'flex-start', backgroundColor: C.teal, borderRadius: 14, paddingVertical: 10, paddingHorizontal: 16, flexDirection: 'row', alignItems: 'center', gap: 8, opacity: pressed ? 0.7 : 1 })}
          >
            <Text style={{ color: '#fff', fontWeight: '800' }}>Hozir oʻrganish</Text>
            <Ionicons name="arrow-forward" size={16} color="#fff" />
          </Pressable>
        </View>
        <Ring value={Math.min(1, today / DAILY_GOAL)} label={`${Math.min(today, DAILY_GOAL)}/${DAILY_GOAL}`} />
      </View>

      <View style={{ backgroundColor: C.tealSoft, borderRadius: 20, padding: 18, flexDirection: 'row', alignItems: 'center', gap: 14, overflow: 'hidden' }}>
        <Text style={{ fontSize: 34 }}>🏆</Text>
        <View style={{ flex: 1 }}>
          <Text style={{ color: C.ink, fontSize: 17, fontWeight: '800' }}>Davom eting!</Text>
          <Text style={{ color: C.muted, fontSize: 13, marginTop: 2 }}>Siz C1 sari yoʻldasiz!</Text>
        </View>
        <Ionicons name="flag" size={42} color="#8E80F5" />
      </View>
    </TabScreen>
  );
}

/** Small German flag in a circle. */
function Flag() {
  return (
    <View style={{ width: 34, height: 34, borderRadius: 17, overflow: 'hidden', borderWidth: 1, borderColor: C.line }}>
      <View style={{ flex: 1, backgroundColor: '#000' }} />
      <View style={{ flex: 1, backgroundColor: '#DD0000' }} />
      <View style={{ flex: 1, backgroundColor: '#FFCE00' }} />
    </View>
  );
}

/** Circular progress ring with a label in the middle. */
function Ring({ value, label, size = 76 }: { value: number; label: string; size?: number }) {
  const r = size / 2 - 6;
  const len = 2 * Math.PI * r;
  return (
    <View style={{ width: size, height: size, alignItems: 'center', justifyContent: 'center' }}>
      <Svg width={size} height={size} style={{ position: 'absolute' }}>
        <Circle cx={size / 2} cy={size / 2} r={r} stroke={C.line} strokeWidth={6} fill="none" />
        <Circle
          cx={size / 2}
          cy={size / 2}
          r={r}
          stroke={C.teal}
          strokeWidth={6}
          fill="none"
          strokeLinecap="round"
          strokeDasharray={`${len} ${len}`}
          strokeDashoffset={len * (1 - value)}
          transform={`rotate(-90 ${size / 2} ${size / 2})`}
        />
      </Svg>
      <Text style={{ color: C.ink, fontWeight: '800', fontSize: 16 }}>{label}</Text>
    </View>
  );
}
