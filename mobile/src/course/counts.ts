// Progress counts shared by the home, vocabulary, learn, level and statistics screens.
import { getUnit, UNITS } from './data';
import { dayKey, isComplete, type Day, type Progress } from './progress';
import type { UnitSummary } from './types';

export type Count = { done: number; total: number };

/** All levels shown in the app; only levels with units have content yet. */
export const LEVEL_INFO = [
  { level: 'A1', name: 'Boshlangʻich' },
  { level: 'A2', name: 'Asosiy' },
  { level: 'B1', name: 'Oʻrta' },
  { level: 'B2', name: 'Oʻrtadan yuqori' },
  { level: 'C1', name: 'Yuqori' },
] as const;

export const levelName = (level: string) => LEVEL_INFO.find((l) => l.level === level)?.name ?? level;
export const levelUnits = (level: string): UnitSummary[] => UNITS.filter((u) => u.level === level);
export const hasContent = (level: string) => levelUnits(level).length > 0;

/** Core words learned in a unit (the word cards show core words by default). */
export function wordCount(n: number, p: Pick<Progress, 'known'>): Count {
  const core = getUnit(n).words.filter((w) => w.core);
  return { done: core.filter((w) => p.known[w.id]).length, total: core.length };
}

/** Exercises finished in a unit (a tick: every answer right, or the model answer seen). */
export function exerciseCount(n: number, p: Pick<Progress, 'done' | 'scores'>): Count {
  const ex = getUnit(n).exercises;
  return { done: ex.filter((x) => isComplete(x, p)).length, total: ex.length };
}

export function sumCounts(units: UnitSummary[], f: (n: number) => Count): Count {
  return units.reduce(
    (a, u) => {
      const c = f(u.unit);
      return { done: a.done + c.done, total: a.total + c.total };
    },
    { done: 0, total: 0 },
  );
}

/** Words learned today. */
export const todayWords = (p: Pick<Progress, 'days'>) => p.days[dayKey()]?.w ?? 0;

/** Days in a row with any activity, counting back from today (or yesterday if today is still empty). */
export function streak(days: Record<string, Day>): number {
  const active = (d: Date) => {
    const v = days[dayKey(d)];
    return !!v && v.w + v.x > 0;
  };
  const d = new Date();
  if (!active(d)) d.setDate(d.getDate() - 1);
  let n = 0;
  while (active(d)) {
    n++;
    d.setDate(d.getDate() - 1);
  }
  return n;
}

/** The last `n` days, oldest first, with that day's activity. */
export function lastDays(days: Record<string, Day>, n: number): { date: Date; day: Day }[] {
  const out: { date: Date; day: Day }[] = [];
  for (let i = n - 1; i >= 0; i--) {
    const d = new Date();
    d.setDate(d.getDate() - i);
    out.push({ date: d, day: days[dayKey(d)] ?? { w: 0, x: 0 } });
  }
  return out;
}

/** The learner's level for now (until the placement test exists): the first level not finished. */
export function currentLevel(p: Progress): string {
  for (const { level } of LEVEL_INFO) {
    if (!hasContent(level)) return level;
    const c = sumCounts(levelUnits(level), (n) => exerciseCount(n, p));
    if (c.done < c.total) return level;
  }
  return 'C1';
}
