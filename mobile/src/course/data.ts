import type { Unit, UnitSummary } from './types';
import { UNIT_FILES } from './files';

export const UNITS: UnitSummary[] = require('../../assets/course/index.json');

const cache = new Map<number, Unit>();

export function getUnit(n: number): Unit {
  let u = cache.get(n);
  if (!u) {
    const load = UNIT_FILES[n];
    if (!load) throw new Error(`unit ${n} not found`);
    u = load() as Unit;
    cache.set(n, u);
  }
  return u;
}

export { ART, AUDIO_BYTES } from './files';
