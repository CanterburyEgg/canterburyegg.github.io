// Ambient townsfolk generation (pure, seeded per planet).
import { Rng } from './rng.js';
import { randomLook } from './character_look.js';
import { SPECIES, ALIEN_IDS, SPECIES_PER_PLANET } from '../data/aliens.js';
import { FIRST_NAMES, LAST_NAMES, ALIEN_SYLLABLES, ROBOT_NAMES, AMBIENT_TINTS, AMBIENT_ACCENTS, SKINS, ROLE_QUIPS, QUIRK_QUIPS, FEATURE_QUIPS, OCCUPATIONS } from '../data/npcs.js';

const ACCESSORY_POOL = { humanoid: ['cap', 'scarf', 'apron', null, null], blob_alien: ['scarf', 'reading_goggles', null], robot_small: ['antenna', 'tiny_bowtie', null] };

function frontOf(b, dist) {
  // building local +z (door side) in world = (-sin rot, cos rot)
  return { x: b.x - Math.sin(b.rot) * (b.d / 2 + dist), z: b.z + Math.cos(b.rot) * (b.d / 2 + dist) };
}

// Each settlement draws its aliens from a few species, so towns on different planets feel distinct.
export function planetSpecies(seed) {
  const rng = new Rng(seed + ':species');
  const n = rng.int(SPECIES_PER_PLANET[0], SPECIES_PER_PLANET[1]);
  return rng.shuffle([...ALIEN_IDS]).slice(0, n);
}

function makeLook(rng, species) {
  const alienW = 3 / species.length;
  const body = rng.weighted([['humanoid', 5], ['robot_small', 1], ...species.map((s) => [s, alienW])]);
  const sp = SPECIES[body];
  if (sp) {
    const acc = rng.pick(sp.accessories);
    return {
      body,
      tint: rng.pick(sp.tints),
      accent: rng.pick(sp.accents),
      skin: rng.pick(SKINS),
      scale: rng.range(sp.scale[0], sp.scale[1]),
      v: [rng.float(), rng.float(), rng.float()],
      accessories: acc ? [acc] : [],
      voice: { pitch: rng.range(sp.voice.pitch[0], sp.voice.pitch[1]), wobble: rng.range(sp.voice.wobble[0], sp.voice.wobble[1]), bitcrush: !!sp.voice.bitcrush },
    };
  }
  const acc = rng.pick(ACCESSORY_POOL[body]);
  return {
    body,
    tint: rng.pick(AMBIENT_TINTS),
    accent: rng.pick(AMBIENT_ACCENTS),
    skin: rng.pick(SKINS),
    scale: body === 'robot_small' ? rng.range(0.7, 0.9) : rng.range(0.9, 1.08),
    accessories: acc ? [acc] : [],
    voice: { pitch: rng.range(0.75, 1.4), wobble: rng.range(0, 0.3), bitcrush: body === 'robot_small' },
  };
}

// An individual's name, by species rule (syllables or a list of real words).
function speciesName(rng, sp, fresh) {
  const n = sp.names;
  if (n.kind === 'list') return fresh(() => rng.pick(n.list));
  const word = () => { const w = rng.pick(n.start) + rng.pick(n.end); return w[0].toUpperCase() + w.slice(1).toLowerCase(); };
  return rng.chance(n.twoPart || 0) ? `${fresh(word)} ${fresh(word)}` : fresh(word);
}

export function generateAmbientNpcs(P) {
  const rng = new Rng(P.meta.seed + ':npcs');
  const species = planetSpecies(P.meta.seed);
  // Unique first and last names within the settlement; style depends on body type.
  const used = new Set();
  const fresh = (gen) => {
    for (let k = 0; k < 40; k++) {
      const v = gen();
      if (!used.has(v)) { used.add(v); return v; }
    }
    return gen();
  };
  const alienWord = () => {
    const w = rng.pick(ALIEN_SYLLABLES.start) + (rng.chance(0.7) ? rng.pick(ALIEN_SYLLABLES.end) : '');
    return w[0].toUpperCase() + w.slice(1).toLowerCase();
  };
  const nameFor = (look) => {
    if (look.body === 'robot_small') return fresh(() => rng.pick(ROBOT_NAMES));
    if (look.body === 'blob_alien') return rng.chance(0.5) ? fresh(alienWord) : `${fresh(alienWord)} ${fresh(alienWord)}`;
    if (SPECIES[look.body]) return speciesName(rng, SPECIES[look.body], fresh);
    return `${fresh(() => rng.pick(FIRST_NAMES))} ${fresh(() => rng.pick(LAST_NAMES))}`;
  };
  // Humanoids get a faceted-human look from their own seeded stream (so names/positions don't shift
  // when the look generator changes). Townsfolk span the whole height range.
  const npc = (base, look) => {
    const d = { ...base, name: nameFor(look), ...look };
    if (look.body === 'humanoid') {
      const lr = new Rng(`${P.meta.seed}:look:${base.id}`);
      d.human = randomLook(() => lr.float());
      d.human.height = 88 + Math.floor(lr.float() * 25);
    }
    return d;
  };
  const out = [];
  const o = P.outpost;
  const shop = o.buildings.find((b) => b.kind === 'shop');
  const locker = o.buildings.find((b) => b.kind === 'locker');
  if (shop) {
    const p = frontOf(shop, 1.4);
    out.push(npc({ id: 'shopkeeper', role: 'shopkeeper', x: p.x, z: p.z, faceX: o.x, faceZ: o.z }, makeLook(rng, species)));
  }
  if (locker) {
    const p = frontOf(locker, 1.4);
    out.push(npc({ id: 'clerk', role: 'clerk', x: p.x, z: p.z, faceX: o.x, faceZ: o.z }, makeLook(rng, species)));
  }
  const locals = rng.int(3, 6);
  // occupations come from their own stream so adding them didn't change anyone's name or look
  const jobs = new Rng(P.meta.seed + ':jobs').shuffle(Object.keys(OCCUPATIONS));
  for (let k = 0; k < locals; k++) {
    const a = rng.range(0, Math.PI * 2), r = rng.range(3, 8);
    out.push(npc({
      id: `local${k}`, role: 'local', occupation: jobs[k % jobs.length],
      x: o.x + Math.cos(a) * r, z: o.z + Math.sin(a) * r,
      wander: { cx: o.x, cz: o.z, r: 9 },
    }, makeLook(rng, species)));
  }
  return out;
}

// What each townsperson says, as an ordered list they cycle through. Own lines first (role or
// occupation), then the town's shared lines (general chatter, local features, planet quirks) dealt
// out round-robin, so no two people in the same town ever say the same thing.
// people: [{ id, role, occupation }]; features: { lake, bridges, sweeper, tower }.
export function townLines(people, quirks, features = {}, seed = '') {
  const rng = new Rng(seed + ':lines');
  const shared = [...ROLE_QUIPS.local];
  for (const [f, lines] of Object.entries(FEATURE_QUIPS)) if (features[f]) shared.push(...lines);
  // quirk lines go first in the deal so everyone mentions the planet's oddities early
  const quirkLines = quirks.flatMap((q) => QUIRK_QUIPS[q] || []);
  const deal = [...rng.shuffle(quirkLines), ...rng.shuffle(shared)];
  const out = {};
  for (const p of people) {
    const own = p.occupation && OCCUPATIONS[p.occupation] ? OCCUPATIONS[p.occupation].lines : ROLE_QUIPS[p.role] || [];
    out[p.id] = { own: rng.shuffle([...own]), extra: [] };
  }
  deal.forEach((line, i) => out[people[i % people.length].id].extra.push(line));
  const res = {};
  for (const p of people) {
    // weave: an own line, then a shared one, so the planet comes up on the second chat
    const { own, extra } = out[p.id], lines = [];
    for (let i = 0; i < Math.max(own.length, extra.length); i++) { if (own[i]) lines.push(own[i]); if (extra[i]) lines.push(extra[i]); }
    res[p.id] = lines;
  }
  return res;
}

export function occupationTitle(id) { return (OCCUPATIONS[id] && OCCUPATIONS[id].title) || null; }
