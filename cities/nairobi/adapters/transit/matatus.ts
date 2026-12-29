import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { defineAdapter } from '../../../../server/src/core/adapter.ts';
import { inBounds, type Entity } from '../../../../shared/model.ts';
import { matatus, type Survey } from './_matatu.ts';

/**
 * Matatus, simulated. Nobody publishes where they are, so these run the routes Digital Matatus mapped, as often and as fast
 * as its 2014 survey found. Everything is marked `simulated`.
 */
let survey: Survey | undefined;
// a few of the city's many liveries, one to a route
const PAINT = ['#d8a62a', '#c8413a', '#2f7fb8', '#3a9a62', '#8a4fa8', '#e07a35', '#d9d4c8', '#2a9d9a'];

export default defineAdapter({
  id: 'matatus-nairobi',
  intervalMs: 12e3,
  staleAfterMs: 120e3,
  async poll(ctx) {
    survey ??= JSON.parse(readFileSync(fileURLToPath(new URL('../../matatu.json', import.meta.url)), 'utf8')) as Survey;
    const now = Date.now();
    ctx.setEntities(matatus(survey, now).filter((m) => inBounds(m.lat, m.lon)).map((m): Entity => ({
      id: `matatus-nairobi:${m.id}`, kind: 'bus', source: 'matatus-nairobi', basis: 'simulated', label: `Matatu ${m.trip.n}, ${m.trip.name}`,
      lat: +m.lat.toFixed(5), lon: +m.lon.toFixed(5), heading: Math.round(m.heading), speed: +m.speed.toFixed(1), t: now, expires: now + 60e3,
      props: { what: 'Matatu', route: 'M' + m.trip.n, to: m.trip.to, via: m.trip.via, color: PAINT[[...m.trip.n].reduce((s, c) => s + c.charCodeAt(0), 0) % PAINT.length] },
    })));
  },
});
