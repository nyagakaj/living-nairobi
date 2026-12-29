import { localDate, localTime } from '../../../../server/src/core/adapter.ts';
import { along, type Line } from './_timetable.ts';

export interface Trip { id: string; n: string; name: string; via: string; to: string; line: string; /** [metres along the line, seconds since leaving] */ at: [number, number][]; /** [from, until, seconds between vehicles], in seconds of the day */ freq: [number, number, number][] }
export interface Survey { source: string; lines: Record<string, Line['line']>; trips: Trip[] }
export interface Matatu { id: string; trip: Trip; lat: number; lon: number; heading: number; speed: number }

/** One vehicle in this many is drawn. All of them, over 2,000 at the peak, would bury the city and slow a phone. */
export const SHARE = 3;

/** Where the survey's headways and running times put matatus at a moment. A picture of the usual traffic, not of any vehicle. */
export function matatus(s: Survey, now: number, share = SHARE): Matatu[] {
  const out: Matatu[] = [], midnight = localTime(localDate(now))!, sec = (now - midnight) / 1000;
  s.trips.forEach((t, k) => {
    const last = t.at[t.at.length - 1], dur = last[1], fwd = last[0] > t.at[0][0], line = s.lines[t.line];
    for (const [a, b, gap] of t.freq) {
      const lo = Math.max(0, Math.ceil((sec - dur - a) / gap)), hi = Math.min(Math.ceil((b - a) / gap) - 1, Math.floor((sec - a) / gap));
      for (let i = lo; i <= hi; i++) {
        if ((i + k) % share) continue;
        const run = sec - a - i * gap; let j = 1; while (j < t.at.length - 1 && t.at[j][1] < run) j++;
        const p = t.at[j - 1], q = t.at[j], f = Math.max(0, Math.min(1, (run - p[1]) / (q[1] - p[1] || 1)));
        out.push({ id: `${t.id}-${a}-${i}`, trip: t, ...along({ length: 0, stops: {}, line }, p[0] + (q[0] - p[0]) * f, fwd), speed: Math.abs(q[0] - p[0]) / (q[1] - p[1] || 1) });
      }
    }
  });
  return out;
}
