// Creature behavior: skittish herds, the Vorm ambush, Dart Fly dives, the Grondak slam and weak spot,
// telegraphs that can be dodged. Flat open test ground. Run: jsc -m tests/behavior_check.mjs
import { updateCreatures, hurtCreature, weakSpotMult, applyEffects } from '../js/creatures.js';
import { creatureStats } from '../js/combat.js';
import { CREATURES } from '../data/creatures.js';

const log = typeof print === 'function' ? print : console.log;
let failures = 0;
const ok = (c, m) => { if (!c) { failures++; log('  FAIL: ' + m); } };
let seed = 7;
const rand = () => ((seed = (seed * 16807) % 2147483647) / 2147483647);

function make(family, x, z, extra = {}) {
  const st = creatureStats(CREATURES[family], 1, 'scrub', 0);
  return { id: family + x + ',' + z + (extra.leader ? 'L' : ''), family, name: st.name, tier: 1, stars: 0, leader: false, denX: 0, denZ: 0, x, z, facing: 0,
    hp: st.hp, maxHp: st.hp, damage: st.damage, xp: st.xp, state: 'idle', timer: 99, atk: 0, deadUntil: 0, lastHurt: -99, ...extra };
}
function run(list, player, secs, onEv = () => {}, t0 = 0) {
  const ctx = { dt: 0.05, player, canStand: () => true, zones: [], rand };
  for (let t = t0; t < t0 + secs; t += 0.05) for (const e of updateCreatures(list, { ...ctx, t })) onEv(e, t);
  return t0 + secs;
}
const dist = (c, p) => Math.hypot(c.x - p.x, c.z - p.z);

// --- Gallox: the herd bolts when you get close; hurt one and the leader charges
{
  const herd = [make('gallox', 0, 0, { leader: true }), make('gallox', 1.5, 0), make('gallox', -1.5, 0.5), make('gallox', 0.5, -1.5)];
  const player = { x: 5, z: 0, alive: true };
  const before = herd.map((c) => dist(c, player));
  run(herd, player, 2);
  ok(herd.every((c) => c.state === 'flee'), `the whole herd flees (${herd.map((c) => c.state).join(',')})`);
  ok(herd.every((c, i) => dist(c, player) > before[i] + 2), 'and runs away from you');
  // now hit one of them from close range
  const h2 = [make('gallox', 0, 0, { leader: true }), make('gallox', 1.5, 0), make('gallox', -1.5, 0.5)];
  const p2 = { x: 6, z: 0, alive: true };
  hurtCreature(h2[1], 3, 0);
  let charge = null;
  run(h2, p2, 4, (e) => { if (e.type === 'telegraph' && e.creature === h2[0]) charge = charge || e.shape; });
  ok(h2[0].state === 'chase' || h2[0].dash || charge, `the leader turns on you (${h2[0].state})`);
  ok(charge && charge.type === 'line', 'with a charge telegraphed as a line');
  ok(h2[2].state === 'flee', `the rest of the herd flees (${h2[2].state})`);
}

// --- Vorm: never moves, erupts when you step close, spits at range
{
  const v = make('vorm', 0, 0);
  const player = { x: 3, z: 0, alive: true };
  let erupt = null, spits = 0;
  run([v], player, 3, (e) => { if (e.type === 'telegraph') erupt = erupt || e.shape; if (e.type === 'attack' && e.ranged) spits++; });
  ok(erupt && erupt.type === 'circle', 'Vorm erupts with a circle telegraph');
  player.x = 6;
  run([v], player, 6, (e) => { if (e.type === 'attack' && e.ranged) spits++; }, 3);
  ok(spits > 0, `Vorm spits at range (${spits})`);
  ok(v.x === 0 && v.z === 0, 'Vorm never leaves its mound');
  player.x = 20;
  run([v], player, 2, () => {}, 9);
  ok(v.state !== 'chase', `Vorm gives up when you walk off (${v.state})`);
}

// --- Dart Fly: aggressive, dives from range with a line telegraph
{
  const f = make('dart_fly', 0, 0);
  const player = { x: 9, z: 0, alive: true };
  let dive = null;
  run([f], player, 3, (e) => { if (e.type === 'telegraph') dive = dive || e.shape; });
  ok(dive && dive.type === 'line', 'Dart Fly dives along a telegraphed line');
}

// --- Grondak: slam lands only if you stay in the circle; weak spot behind
{
  const g1 = make('grondak', 0, 0), pIn = { x: 2, z: 0, alive: true };
  let bigHits = 0, tele = null;
  run([g1], pIn, 2.5, (e) => { if (e.type === 'telegraph') tele = e; if (e.type === 'attack' && e.big) bigHits++; });
  ok(tele && tele.shape.type === 'circle', 'Grondak telegraphs its slam as a circle');
  ok(bigHits === 1, `standing in the circle gets you slammed (${bigHits})`);
  const g2 = make('grondak', 0, 0), pDodge = { x: 2, z: 0, alive: true };
  let dodgedHits = 0;
  run([g2], pDodge, 2.5, (e) => { if (e.type === 'telegraph') pDodge.x = 7; if (e.type === 'attack' && e.big) dodgedHits++; });
  ok(dodgedHits === 0, 'stepping out of the circle dodges the slam');
  const g3 = make('grondak', 0, 0, { facing: 0 }); // facing +z
  ok(weakSpotMult(g3, 0, -3) > 1, 'hits from behind find the weak spot');
  ok(weakSpotMult(g3, 0, 3) === 1 && weakSpotMult(g3, 3, 0) === 1, 'hits from the front or side do not');
  ok(weakSpotMult(make('skarl', 0, 0), 0, -3) === 1, 'families without a weak spot take normal damage');
  // a stun interrupts the windup
  const g4 = make('grondak', 0, 0), p4 = { x: 2, z: 0, alive: true };
  let cancelled = false, landed = 0;
  run([g4], p4, 0.6, (e, t) => { if (e.type === 'telegraph') applyEffects(g4, { stun: 2 }, t, 1); if (e.type === 'bigCancel') cancelled = true; if (e.type === 'attack' && e.big) landed++; });
  run([g4], p4, 1.5, (e) => { if (e.type === 'bigCancel') cancelled = true; if (e.type === 'attack' && e.big) landed++; }, 0.6);
  ok(cancelled && landed === 0, 'a stun interrupts a big attack');
}

// --- Skarl: still hunt on sight, and lunge
{
  const pack = [make('skarl', 0, 0, { leader: true }), make('skarl', 1, 0)];
  const player = { x: 8, z: 0, alive: true };
  let lunges = 0, bites = 0;
  run(pack, player, 8, (e) => { if (e.type === 'telegraph') lunges++; if (e.type === 'attack' && !e.big) bites++; });
  ok(lunges > 0 && bites > 0, `Skarl lunge (${lunges}) and bite (${bites})`);
}

log(failures ? `${failures} FAILURES` : 'ALL CHECKS PASSED');
