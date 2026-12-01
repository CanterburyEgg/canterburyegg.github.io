// =====================================================================
// CREATURES (M2). Five families: the Skarl (wolf-like pack hunters, the combat quest's family),
// Gallox, Vorm, Dart Fly and Grondak. All five are modeled; spawnWeight scales how often each appears
// in the world (0 = never).
//
// temperament: 'aggressive' hunts on sight, 'territorial' attacks when you get close or hit it,
//              'skittish' flees and only fights back when cornered.
// Stats are per planet tier (index 0 = tier 1). Where a family lives and which local form it takes
// come from the den site's traits (habitat below), and any creature can roll 0 to 3 stars.
// =====================================================================

export const CREATURES = {
  skarl: {
    name: 'Skarl',
    temperament: 'aggressive',
    pack: [2, 3],                 // how many spawn together
    hp: [12, 30, 55, 90],
    damage: [2, 5, 9, 14],        // max hit before armor (tier 1 is gentle: a fresh drifter with a machete wins)
    ticks: 4,                     // attack every 4 ticks (2.4s)
    reach: 1.7,
    speed: 4.6,                   // m/s when chasing (a touch faster than you, so you can't just walk away)
    aggroRadius: 11,
    leash: 26,                    // gives up beyond this distance from its den
    xp: [14, 30, 55, 90],         // Melee XP is per damage dealt; this is a kill bonus
    // [fur, dark, accent] per local form (same order as variants), far apart so forms read at a glance
    colors: [['#b08a5a', '#5a4430', '#e8d2a8'], ['#5a6f8a', '#2a3448', '#c9d8e8'], ['#5a3f6a', '#24162e', '#6af0d8'], ['#3a3434', '#161212', '#ff6a2a']],
    // each region's Skarl has its own body quirk (creature_models.js):
    // scrub: scruffy, short-legged, huge ears · ridge: tall mane crest, long legs, pale stripes
    // dusk: swept-back horns, four glowing eyes, twin tails · ash: bone plates down the back, tusks, ember cracks
    variants: ['scrub', 'ridge', 'dusk', 'ash'],
    // habitat: how much each trait draws this family to a den site (see HABITATS below). Skarl follow prey.
    habitat: { open: 1, dry: 0.6, forested: 0.5, high: 0.3 }, preyBonus: { family: 'gallox', radius: 70, weight: 2 },
    // big attack: circles in, then a short lunge (line telegraph)
    big: { kind: 'dash', windup: 0.7, length: 4.5, width: 1.2, speed: 14, mult: 1.3, cd: 8, minRange: 2.5, maxRange: 5 },
    spawnWeight: 3,
  },
  // Herd grazers. Skittish: they bolt when you get close; if the herd is attacked, the big one
  // charges (line telegraph, Phase C).
  gallox: {
    name: 'Gallox',
    temperament: 'skittish',
    pack: [3, 5],
    hp: [20, 45, 80, 130],
    damage: [3, 6, 11, 17],
    ticks: 5,
    reach: 2.0,
    speed: 5.2,
    aggroRadius: 9,
    leash: 30,
    xp: [16, 34, 62, 100],
    colors: [['#c8a46a', '#6e5232', '#f2e2bc'], ['#8a94a0', '#3e4652', '#e8ecf0'], ['#4a5a8a', '#1e2440', '#9af0ff'], ['#6a5a50', '#2a2220', '#ff8a3a']],
    // scrub: shaggy fringe, curled horns · ridge: long legs, branching antlers
    // dusk: glowing spots down the back, long drooping ears · ash: stone hump, broad flat horns
    variants: ['scrub', 'ridge', 'dusk', 'ash'],
    habitat: { open: 1, forage: 1.2, wet: 0.3 },
    flee: { radius: 6, sec: 4 },  // bolts when you come this close; the whole herd goes with it
    // only the herd's leader fights: it charges when the herd is attacked (line telegraph)
    big: { kind: 'dash', windup: 1.0, length: 9, width: 1.8, speed: 16, mult: 1.6, cd: 7, minRange: 2.5, maxRange: 9, leaderOnly: true },
    spawnWeight: 2,
  },
  // Burrowing ambusher. Territorial: sits in its mound and erupts when you step close (circle
  // telegraph, Phase C), then spits.
  vorm: {
    name: 'Vorm',
    temperament: 'territorial',
    pack: [1, 1],
    hp: [26, 60, 105, 170],
    damage: [4, 8, 13, 20],
    ticks: 4,
    reach: 7,                     // spit range
    speed: 0,
    aggroRadius: 8,
    leash: 10,
    xp: [22, 46, 84, 135],
    colors: [['#a8805a', '#5a3e28', '#e8c890'], ['#7a8a6a', '#3a4430', '#d8e0c0'], ['#6a3a6a', '#2a142a', '#ff6ad8'], ['#4a3a34', '#1a1210', '#ff5a1a']],
    // scrub: bristly segments · ridge: stone rings · dusk: glowing lure on a stalk · ash: magma mouth, ember bands
    variants: ['scrub', 'ridge', 'dusk', 'ash'],
    habitat: { sandy: 1.5, soft: 1, dry: 0.5 },
    stationary: true,             // never leaves its mound
    ranged: true,                 // its normal attack is a spit, out to reach
    big: { kind: 'circle', windup: 1.2, radius: 2.6, offset: 0, mult: 1.6, cd: 8, maxRange: 3.4 }, // erupts
    spawnWeight: 1,
  },
  // Flying pests. Aggressive, in swarms, low health; dive attacks (line telegraph, Phase C).
  dart_fly: {
    name: 'Dart Fly',
    temperament: 'aggressive',
    pack: [3, 5],
    hp: [6, 14, 26, 42],
    damage: [2, 4, 7, 11],
    ticks: 3,
    reach: 1.6,
    speed: 5.0,
    aggroRadius: 12,
    leash: 24,
    xp: [8, 16, 30, 48],
    colors: [['#c8b040', '#4a3a18', '#f8f0a0'], ['#4a8a6a', '#1a3a2a', '#c0f0d8'], ['#3a3a6a', '#141428', '#b8ff5a'], ['#5a2a2a', '#1a0c0c', '#ff4a2a']],
    // scrub: banded abdomen · ridge: long wings, trailing streamers · dusk: lantern tail · ash: spiked shell, barbed stinger
    variants: ['scrub', 'ridge', 'dusk', 'ash'],
    habitat: { water: 1.5, wet: 1, damp: 0.8 },
    big: { kind: 'dash', windup: 0.8, length: 7, width: 1.0, speed: 18, mult: 1.5, cd: 6, minRange: 2.5, maxRange: 7 }, // dive
    spawnWeight: 1.5,
  },
  // Armored brute. Territorial and slow: a ground slam (big circle telegraph, Phase C), and a
  // soft glowing weak spot on its back.
  grondak: {
    name: 'Grondak',
    temperament: 'territorial',
    pack: [1, 1],
    hp: [40, 90, 160, 260],
    damage: [5, 10, 16, 24],
    ticks: 6,                     // slow, heavy swings (3.6s)
    reach: 2.3,
    speed: 3.2,                   // slower than you: you can always walk away
    aggroRadius: 10,              // territorial: notices you at about half this
    leash: 18,
    xp: [40, 80, 150, 240],
    colors: [['#8a7a5a', '#4a4030', '#ffcf5a'], ['#6a7480', '#2e343c', '#7ae0ff'], ['#5a4a6e', '#221a2e', '#ff7ae0'], ['#3a3636', '#121010', '#ff5a1a']],
    // scrub: moss and brush on its plates · ridge: crystal spikes on the shoulders
    // dusk: horn crest, glowing eyes · ash: obsidian plates with lava seams
    variants: ['scrub', 'ridge', 'dusk', 'ash'],
    habitat: { high: 1.5, rocky: 1.5, exposed: 0.5 },
    big: { kind: 'circle', windup: 1.5, radius: 3, offset: 1.1, mult: 2, cd: 9, maxRange: 2.8 }, // ground slam
    weakSpot: { mult: 1.5, behind: 0.5 }, // hits from behind (more than ~120 degrees off its facing) land harder
    spawnWeight: 1,
  },
};

// Spawning: packs per planet scale with size; never within this distance of a settlement.
export const SPAWN = { packsPerKm2: 9, minPacks: 4, maxPacks: 30, safeRadius: { outpost: 70, camp: 40 }, respawnSec: 75 };
// Settlements are safe: creatures won't enter or aggro inside these radii.
export const SAFE_ZONE = { outpost: 38, camp: 18 };

// ---------------------------------------------------------------------
// HABITATS. Biomes and planet conditions describe themselves with traits; families say which traits
// draw them (habitat) and local forms say which traits they're adapted to. A new biome only needs a
// trait list here to get the right animals and forms.
// ---------------------------------------------------------------------
export const BIOME_TRAITS = {
  meadow: ['open', 'forage', 'soft'],
  scrub: ['dry', 'open', 'sandy'],
  rocky: ['high', 'rocky', 'exposed'],
  grove: ['forested', 'shaded', 'damp', 'forage'],
  shore: ['wet', 'open', 'sandy', 'water'],
};
// Planet quirks add traits everywhere on the planet.
export const QUIRK_TRAITS = { ash_fall: ['ashen'], endless_dusk: ['dim'], spore_fog: ['damp', 'dim'], tidal_shores: ['wet'] };
// The world beyond the shore adds a trait to shoreline sites.
export const BORDER_TRAITS = { sea: ['water'], lava: ['ashen'], toxic_marsh: ['toxic', 'wet'] };
// Local forms: the traits each is adapted to (a den takes the best match; scrub if nothing fits).
// Meadow and Shore borrow the Scrub form until they get looks of their own.
export const FORM_TRAITS = {
  scrub: { dry: 1, open: 0.6, sandy: 0.6 },
  ridge: { high: 1, rocky: 1 },
  dusk: { dim: 1.5, shaded: 1 },
  ash: { ashen: 3 },
};
export const FORM_NAMES = { scrub: 'Scrub', ridge: 'Ridge', dusk: 'Dusk', ash: 'Ash' };

// Stars: rare stronger individuals. Each star adds a full base worth of health, half again the
// damage and the kill XP, a little size and a faint glow. Pack leaders roll twice as often.
export const STARS = { odds: [0.10, 0.03, 0.005], hpPer: 1, damagePer: 0.5, xpPer: 1, scalePer: 0.1, leaderOddsMult: 2 };
