// Learner progress on the device: finished exercises and learned words.
import AsyncStorage from '@react-native-async-storage/async-storage';
import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from 'react';

type Progress = { done: Record<string, true>; known: Record<string, true> };
type Ctx = Progress & {
  markDone: (exerciseId: string) => void;
  setKnown: (wordId: string, known: boolean) => void;
};

const KEY = 'progress.v1';
const ProgressContext = createContext<Ctx | null>(null);

export function ProgressProvider({ children }: { children: ReactNode }) {
  const [state, setState] = useState<Progress>({ done: {}, known: {} });

  useEffect(() => {
    AsyncStorage.getItem(KEY)
      .then((raw) => raw && setState({ done: {}, known: {}, ...JSON.parse(raw) }))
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
      markDone: (id) => update((p) => ({ ...p, done: { ...p.done, [id]: true } })),
      setKnown: (id, known) =>
        update((p) => {
          const k = { ...p.known };
          if (known) k[id] = true;
          else delete k[id];
          return { ...p, known: k };
        }),
    }),
    [state, update],
  );
  return <ProgressContext.Provider value={value}>{children}</ProgressContext.Provider>;
}

export function useProgress(): Ctx {
  const c = useContext(ProgressContext);
  if (!c) throw new Error('useProgress outside ProgressProvider');
  return c;
}
