// =====================================================================
// COMBAT RULES (M2 core). Pure JS: no DOM, no Three.js, testable headlessly.
// Auto-attacks always hit (no RS whiffs); armor reduces damage taken; levels add a little.
// =====================================================================
import { ITEMS } from '../data/items.js';
import { SLOTS } from '../data/equipment.js';
import { levelForXp } from '../data/skills.js';
import { STARS, FORM_NAMES } from '../data/creatures.js';

export const TICK = 0.6;                 // seconds per game tick
export const UNARMED = { damage: 2, ticks: 4, reach: 1.5, weaponKind: 'fists' };
export const REGEN = { delaySec: 6, perSec: 0.6 }; // out of combat

export function maxHp(vitalityLevel) { return 50 + 10 * vitalityLevel; }
export function hpOf(state) { return maxHp(levelForXp(state.xp.vitality || 0)); }

// Weapon the player swings (equipped melee weapon or fists).
export function weaponOf(state) {
  const id = state.equipment && state.equipment.weapon;
  return (id && ITEMS[id]) || UNARMED;
}

export function totalArmor(state) {
  let a = 0;
  for (const s of SLOTS) { const id = state.equipment && state.equipment[s]; if (id && ITEMS[id] && ITEMS[id].armor) a += ITEMS[id].armor; }
  return a;
}

// Damage a hit deals: weapon damage with some spread, plus a small level bonus. Never below 1.
export function hitDamage(base, level, rand) {
  const spread = 0.65 + rand() * 0.55;            // 65%..120% of the weapon's number
  return Math.max(1, Math.round(base * spread + (level - 1) * 0.18));
}

// Armor: each point shaves ~2.5%, diminishing (40 armor halves damage).
export function armorReduce(raw, armor) {
  return Math.max(1, Math.round(raw * 40 / (40 + armor)));
}

// XP for damage dealt: Melee gets 4 per point, Vitality a third of that (RS-style split).
export function combatXp(damage) { return { melee: damage * 4, vitality: Math.round(damage * 4 / 3) }; }

// Can this item be equipped by this player? Returns { ok, reason }.
export function canEquip(state, def) {
  if (!def || (def.kind !== 'weapon' && def.kind !== 'armor')) return { ok: false, reason: "You can't wear that." };
  const lvl = levelForXp(state.xp[def.skill] || 0);
  if (lvl < def.levelReq) {
    const skill = def.skill[0].toUpperCase() + def.skill.slice(1);
    return { ok: false, reason: `You need ${skill} level ${def.levelReq} to use the ${def.name}.` };
  }
  return { ok: true };
}

// Equip from inventory slot i: the item moves to its equipment slot, whatever was there moves back.
// Mutates state; returns { ok, reason, swapped }.
export function equipFromInventory(state, i) {
  const s = state.inventory[i];
  if (!s) return { ok: false, reason: '' };
  const def = ITEMS[s.id];
  const chk = canEquip(state, def);
  if (!chk.ok) return chk;
  const prev = state.equipment[def.slot] || null;
  state.equipment[def.slot] = s.id;
  state.inventory[i] = prev ? { id: prev, qty: 1 } : null;
  return { ok: true, swapped: prev };
}

// Unequip a slot back into the first free inventory slot.
export function unequip(state, slot) {
  const id = state.equipment[slot];
  if (!id) return { ok: false, reason: '' };
  const free = state.inventory.indexOf(null);
  if (free < 0) return { ok: false, reason: 'Your inventory is full.' };
  state.inventory[free] = { id, qty: 1 };
  state.equipment[slot] = null;
  return { ok: true };
}

// Death: tools stay with you (as do equipped items); everything else goes in the salvage crate.
export function splitForCrate(inventory) {
  const keep = inventory.map((s) => (s && ITEMS[s.id] && ITEMS[s.id].kind === 'tool' ? s : null));
  const crate = inventory.filter((s) => s && !(ITEMS[s.id] && ITEMS[s.id].kind === 'tool')).map((s) => ({ id: s.id, qty: s.qty }));
  return { keep, crate };
}

// Creature stats from a CREATURES entry: planet tier (1-based) sets the base numbers, the local form
// sets the look and name, and stars (0-3) multiply health, damage and XP.
export function creatureStats(def, tier, form = null, stars = 0) {
  const t = Math.max(0, Math.min(def.hp.length - 1, tier - 1));
  const vs = def.variants || [];
  const f = form && vs.includes(form) ? form : vs[0] || null;
  const fi = Math.max(0, vs.indexOf(f));
  const s = Math.max(0, Math.min(3, stars | 0));
  return {
    hp: Math.round(def.hp[t] * (1 + STARS.hpPer * s)),
    damage: Math.round(def.damage[t] * (1 + STARS.damagePer * s)),
    xp: Math.round(def.xp[t] * (1 + STARS.xpPer * s)),
    colors: def.colors[fi], variant: f, stars: s,
    name: f ? `${FORM_NAMES[f]} ${def.name}` : def.name,
  };
}
export const starLabel = (n) => '\u2605'.repeat(n || 0);
