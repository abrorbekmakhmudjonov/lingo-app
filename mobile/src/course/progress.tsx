// Learner progress on the device: finished exercises, exercise scores, learned words, daily activity.
import AsyncStorage from '@react-native-async-storage/async-storage';
import type { Exercise } from './types';
import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from 'react';

/** Result of a checked exercise: last attempt, best attempt, number of attempts. */
export type Score = { correct: number; total: number; best: number; tries: number };

/** Activity of one day (local date "YYYY-MM-DD"): words learned, exercises checked. */
export type Day = { w: number; x: number };

export type Progress = {
  done: Record<string, true>;
  known: Record<string, true>;
  scores: Record<string, Score>;
  days: Record<string, Day>;
};

/** Today's local date as "YYYY-MM-DD". */
export function dayKey(d = new Date()): string {
  const m = String(d.getMonth() + 1).padStart(2, '0');
  const day = String(d.getDate()).padStart(2, '0');
  return `${d.getFullYear()}-${m}-${day}`;
}

const bump = (days: Record<string, Day>, field: keyof Day): Record<string, Day> => {
  const k = dayKey();
  const d = days[k] ?? { w: 0, x: 0 };
  return { ...days, [k]: { ...d, [field]: d[field] + 1 } };
};

const EMPTY: Progress = { done: {}, known: {}, scores: {}, days: {} };
type Ctx = Progress & {
  markDone: (exerciseId: string) => void;
  /** Saves one checked attempt (replaces the last result, keeps the best). */
  saveScore: (exerciseId: string, correct: number, total: number) => void;
  setKnown: (wordId: string, known: boolean) => void;
};

const KEY = 'progress.v1';
const ProgressContext = createContext<Ctx | null>(null);

export function ProgressProvider({ children }: { children: ReactNode }) {
  const [state, setState] = useState<Progress>(EMPTY);

  useEffect(() => {
    AsyncStorage.getItem(KEY)
      .then((raw) => raw && setState({ ...EMPTY, ...JSON.parse(raw) }))
      .catch(() => {});
  }, []);

  const update = useCallback((fn: (p: Progress) => Progress) => {
    setState((p) => {
      const next = fn(p);
      AsyncStorage.setItem(KEY, JSON.stringify(next)).catch(() => {});
      return next;
    });
  }, []);

  const value = useMemo<Ctx>(
    () => ({
      ...state,
      markDone: (id) => update((p) => ({ ...p, done: { ...p.done, [id]: true }, days: p.done[id] ? p.days : bump(p.days, 'x') })),
      saveScore: (id, correct, total) =>
        update((p) => {
          const old = p.scores[id];
          const score: Score = { correct, total, best: Math.max(old?.best ?? 0, correct), tries: (old?.tries ?? 0) + 1 };
          return { ...p, done: { ...p.done, [id]: true }, scores: { ...p.scores, [id]: score }, days: bump(p.days, 'x') };
        }),
      setKnown: (id, known) =>
        update((p) => {
          const k = { ...p.known };
          const isNew = known && !k[id];
          if (known) k[id] = true;
          else delete k[id];
          return { ...p, known: k, days: isNew ? bump(p.days, 'w') : p.days };
        }),
    }),
    [state, update],
  );
  return <ProgressContext.Provider value={value}>{children}</ProgressContext.Provider>;
}

/** Speaking and writing tasks have no right answer: they are complete once the model was shown. */
export const isOpenExercise = (x: Exercise) => x.type === 'speak' || x.type === 'write';

/**
 * An exercise counts as finished (tick, home-screen bar) only when the last check had every
 * answer right; speaking/writing tasks once they were done.
 */
export function isComplete(x: Exercise, p: Pick<Progress, 'done' | 'scores'>): boolean {
  if (isOpenExercise(x)) return !!p.done[x.id];
  const sc = p.scores[x.id];
  return !!sc && sc.total > 0 && sc.correct === sc.total;
}

export function useProgress(): Ctx {
  const c = useContext(ProgressContext);
  if (!c) throw new Error('useProgress outside ProgressProvider');
  return c;
}
