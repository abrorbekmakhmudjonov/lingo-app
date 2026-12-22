// Progress counts per unit, shared by the home screen and the section lists.
import { getUnit } from './data';
import { isComplete, type Progress } from './progress';

/** Core words learned in a unit (the word cards show core words by default). */
export function wordCount(n: number, p: Pick<Progress, 'known'>) {
  const core = getUnit(n).words.filter((w) => w.core);
  return { done: core.filter((w) => p.known[w.id]).length, total: core.length };
}

/** Exercises finished in a unit (a tick: every answer right, or the model answer seen). */
export function exerciseCount(n: number, p: Pick<Progress, 'done' | 'scores'>) {
  const ex = getUnit(n).exercises;
  return { done: ex.filter((x) => isComplete(x, p)).length, total: ex.length };
}
