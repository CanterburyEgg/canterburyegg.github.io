// Townsfolk dialogue: every local has their own occupation and nobody in a town repeats a line.
// Run: jsc -m tests/npc_check.mjs (from experiments/rpg)
import { generateSystem, generatePlanet } from '../js/worldgen.js';
import { generateAmbientNpcs, townLines } from '../js/npcs.js';

const log = typeof print === 'function' ? print : console.log;
let failures = 0;
const ok = (c, m) => { if (!c) { failures++; log('  FAIL: ' + m); } };

let towns = 0, minLines = 99, sample = null;
for (const seed of ['npc1', 'npc2', 'npc3', 'npc4']) {
  const sys = generateSystem(seed);
  for (const pl of sys.planets.slice(0, 3)) {
    const P = generatePlanet(pl);
    const people = generateAmbientNpcs(P);
    const features = { lake: true, bridges: true, sweeper: true, tower: true };
    const lines = townLines(people, P.meta.quirks, features, P.meta.seed);
    const locals = people.filter((p) => p.role === 'local');
    ok(new Set(locals.map((p) => p.occupation)).size === locals.length, `${P.meta.name}: occupations unique`);
    const seen = new Map();
    for (const p of people) {
      const ls = lines[p.id];
      minLines = Math.min(minLines, ls.length);
      ok(ls.length >= 3, `${P.meta.name} ${p.id}: has lines (${ls.length})`);
      for (const l of ls) {
        ok(!seen.has(l), `${P.meta.name}: "${l.slice(0, 40)}" said by ${seen.get(l)} and ${p.id}`);
        seen.set(l, p.id);
      }
    }
    // same seed, same lines
    const again = townLines(generateAmbientNpcs(P), P.meta.quirks, features, P.meta.seed);
    ok(JSON.stringify(again) === JSON.stringify(lines), `${P.meta.name}: lines are deterministic`);
    if (!sample) sample = { name: P.meta.name, p: locals[0], first: lines[locals[0].id].slice(0, 2) };
    towns++;
  }
}
log(`  ${towns} towns checked; fewest lines per person: ${minLines}`);
log(`  ${sample.name}: ${sample.p.name} (${sample.p.occupation}): ${sample.first.join(' / ')}`);
log(failures ? `${failures} FAILURES` : 'ALL CHECKS PASSED');
