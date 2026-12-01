// Habitats, local forms and stars. Run: jsc -m tests/habitat_check.mjs (from experiments/rpg)
import { generateSystem, generatePlanet, worldToCell, BIOME } from '../js/worldgen.js';
import { spawnCreatures, siteTraits, pickForm } from '../js/creatures.js';
import { creatureStats } from '../js/combat.js';
import { CREATURES } from '../data/creatures.js';

const log = typeof print === 'function' ? print : console.log;
let failures = 0;
const ok = (c, m) => { if (!c) { failures++; log('  FAIL: ' + m); } };

// stars scale the numbers
const sk = CREATURES.skarl;
const s0 = creatureStats(sk, 1, 'ridge', 0), s3 = creatureStats(sk, 1, 'ridge', 3);
ok(s0.name === 'Ridge Skarl', `form names the creature (${s0.name})`);
ok(s3.hp === s0.hp * 4, `3 stars = 4x health (${s0.hp} -> ${s3.hp})`);
ok(s3.damage === Math.round(s0.damage * 2.5), `3 stars = 2.5x damage (${s0.damage} -> ${s3.damage})`);
ok(creatureStats(sk, 3, 'scrub').hp === sk.hp[2], 'planet tier sets base health, whatever the form');

const dens = { rocky: { grondak: 0, all: 0 }, other: { grondak: 0, all: 0 } };
const starCount = [0, 0, 0, 0];
let creatures = 0, planets = 0, ashSeen = 0;
for (let s = 1; s <= 10; s++) {
  const sys = generateSystem('habitat' + s);
  for (const pl of sys.planets.slice(0, 4)) {
    const P = generatePlanet(pl);
    const list = spawnCreatures(P);
    planets++;
    const seenDen = new Set();
    for (const c of list) {
      creatures++;
      starCount[c.stars]++;
      const cell = worldToCell(P, c.denX, c.denZ);
      const i = cell.gy * P.W + cell.gx;
      const traits = siteTraits(P, i);
      ok(c.variant === pickForm(CREATURES[c.family], traits), `${P.meta.name}: ${c.name} matches its site (${[...traits].join(',')})`);
      if (c.variant === 'ash') { ashSeen++; ok(traits.has('ashen'), `${P.meta.name}: Ash form only where it's ashen`); }
      const key = c.denX + ',' + c.denZ;
      if (seenDen.has(key)) continue;
      seenDen.add(key);
      const b = P.biome[i] === BIOME.ROCKY ? 'rocky' : 'other';
      dens[b].all++;
      if (c.family === 'grondak') dens[b].grondak++;
    }
  }
}
const rockyShare = dens.rocky.grondak / Math.max(1, dens.rocky.all), otherShare = dens.other.grondak / Math.max(1, dens.other.all);
ok(rockyShare > otherShare * 2, `Grondak favor rocky ground (${(rockyShare * 100).toFixed(0)}% of rocky dens vs ${(otherShare * 100).toFixed(0)}% elsewhere)`);
const starred = (starCount[1] + starCount[2] + starCount[3]) / creatures;
ok(starred > 0.06 && starred < 0.25, `about 1 in 7 creatures has stars (${(starred * 100).toFixed(1)}%)`);
ok(starCount[1] > starCount[2] && starCount[2] >= starCount[3], `fewer creatures at each higher star (${starCount.join(' / ')})`);
log(`  ${creatures} creatures on ${planets} planets; stars 0/1/2/3: ${starCount.join(' / ')}; Ash forms: ${ashSeen}`);
log(`  Grondak: ${dens.rocky.grondak}/${dens.rocky.all} rocky dens, ${dens.other.grondak}/${dens.other.all} other dens`);
log(failures ? `${failures} FAILURES` : 'ALL CHECKS PASSED');
