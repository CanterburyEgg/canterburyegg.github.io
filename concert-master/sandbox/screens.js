// Concert Master screen mockups: drives the real game (../index.html in the iframe) into each screen with frozen
// example data, so feedback is on the actual UI without playing a song. Nothing here changes the game itself; the
// only hook is window.__cmApp (game.js).
import { hydrateSidecarFeatures, buildChart } from '../audio-engine.js';

const frame = document.getElementById('game-frame');
const wrap = document.getElementById('frame-wrap');
const stageEl = document.getElementById('stage');
const listEl = document.getElementById('screen-list');
const noteBox = document.getElementById('note-box');
const NOTES_KEY = 'cm-screen-notes-v1';
const notes = JSON.parse(localStorage.getItem(NOTES_KEY) || '{}');

let win = null;
let doc = null;
let app = null;
let current = 0;
let timers = [];
const trackCache = new Map();

// ---------------------------------------------------------------------------------------------------------------
// helpers
// ---------------------------------------------------------------------------------------------------------------

const $ = (id) => doc.getElementById(id);
const later = (fn, ms) => timers.push(setTimeout(fn, ms));
const every = (fn, ms) => timers.push(setInterval(fn, ms));
const clearTimers = () => {
  timers.forEach((t) => { clearTimeout(t); clearInterval(t); });
  timers = [];
};
const nextFrame = () => new Promise((r) => win.requestAnimationFrame(() => r()));

function wheelIndexOf(id) {
  return app._wheelEntries().findIndex((e) => e.key === id);
}

function resetCommon() {
  clearTimers();
  app.closeSyncCalibrator();
  $('lobby-error').classList.add('hidden');
  app.showRehearsal = false;
  $('rehearsal-toggle').checked = false;
  app.customFile = null;
  app._getJudgedSongTime = () => 0;
  app.pressedLanes = new Array(8).fill(false);
  app.stage.laneBeams.fill(0);
}

async function loadTrack(id) {
  if (trackCache.has(id)) return trackCache.get(id);
  let sc = app.sidecarCache.get(id);
  if (!sc) {
    const resp = await fetch(`../audio/${id}.cadenza.json`, { cache: 'no-cache' });
    sc = await resp.json();
  }
  const t = app._wheelEntries().find((e) => e.key === id)?.track;
  const entry = { sc, title: t ? t.title : id, composer: t ? t.composer : '' };
  trackCache.set(id, entry);
  return entry;
}

// a busy moment (up to ~10 notes on the track), ideally with a hold being played and a chord or ghost key coming
function pickMoment(chart, approach, { wantGhost = false, wantHold = false } = {}) {
  const ns = chart.notes.filter((n) => n.lane >= 0);
  let best = { t: 30, score: -1 };
  for (let i = 0; i < ns.length; i += 3) {
    const t = ns[i].time + 0.18;
    const ahead = ns.filter((n) => n.time > t && n.time < t + approach);
    const ghost = ahead.some((n) => n.lane >= 4);
    if (wantGhost !== ghost) continue;
    const holding = ns.some((n) => n.type === 'hold' && n.time <= t && n.endTime > t + 0.25);
    if (wantHold && !holding) continue;
    const chord = ahead.some((n) => n.isChordPartner);
    const score = Math.min(10, ahead.length) + (holding ? 2 : 0) + (chord ? 2 : 0) + (ghost ? 2 : 0);
    if (score > best.score) best = { t, score };
  }
  return best.t;
}

async function showPlaying(id, density, { judgment = 'perfect', combo = 214, acc = 98.73, score = 412880, pause = false, wantGhost = false, wantHold = false } = {}) {
  const { sc, title, composer } = await loadTrack(id);
  const features = hydrateSidecarFeatures(sc, null);
  const chart = buildChart(features, { keyMode: app.keyModeId, density });
  const T = pickMoment(chart, app.approachTime, { wantGhost, wantHold });

  // everything before the frozen moment has been played; the hold under the strike line is being held
  for (const n of chart.notes) {
    n.hit = false; n.completed = false; n.holding = false; n.missed = false;
    if (n.type === 'tap' && n.time < T - 0.02) n.hit = true;
    if (n.type === 'hold') {
      if (n.endTime < T) n.completed = true;
      else if (n.time <= T) n.holding = true;
    }
  }
  app.activeTrackData = { features, title, composer, buffer: null };
  app.activeChart = chart;
  app.activeDensity = density;
  app.density = density;
  app.activeSongId = id;
  app.pressedLanes = new Array(chart.mode.lanes + 2).fill(false);
  chart.notes.forEach((n) => { if (n.holding && n.lane >= 0) app.pressedLanes[n.lane] = true; });
  app._getJudgedSongTime = () => T;

  app.stats = { ...app._freshStats(), combo, maxCombo: Math.max(combo, 120), score, judgedCount: 1000, weightedHits: acc * 10, miss: judgment === 'miss' ? 4 : 0 };
  $('hud-title').textContent = title;
  $('hud-subtitle').innerHTML = `${composer} · <span class="hud-diff ${density === 'more' ? 'hard' : 'easy'}">${density === 'more' ? 'Hard' : 'Easy'}</span>`;
  $('time-total').textContent = app._formatTime(features.duration);
  $('time-current').textContent = app._formatTime(T);
  app._updateHudStats();

  app._setScreen('paused');
  if (!pause) $('pause-modal').classList.add('hidden');
  const j = $('hud-judgment');
  j.className = judgment ? `judgment-text show judgment-${judgment}` : 'judgment-text';
  j.textContent = judgment ? judgment.toUpperCase() : '';

  await nextFrame();
  app._drawTimelineScrubber(T);
  // keep the strike line alive: the held lane glows, and a hit lands on the beat now and then
  const held = chart.notes.find((n) => n.holding && !n.isChordPartner);
  const pulse = () => {
    if (held) app.stage.laneBeams[held.lane] = 0.9;
    if (!pause && judgment !== 'miss') {
      const lane = held ? (held.lane + 2) % chart.mode.lanes : 1;
      app.stage.triggerHitEffect({ lane, totalLanes: chart.mode.lanes, judgment: judgment || 'perfect' });
    }
  };
  pulse();
  every(pulse, 900);
}

async function showResults({ id, density, rank, acc, combo, score, counts, fc, newBest }) {
  const { title, composer } = await loadTrack(id);
  $('res-title').textContent = title;
  $('res-sub').textContent = composer;
  const diff = $('res-diff');
  diff.textContent = density === 'more' ? 'Hard' : 'Easy';
  diff.className = `hud-diff ${density === 'more' ? 'hard' : 'easy'}`;
  const fcEl = $('res-fc');
  fcEl.textContent = fc === 'pure' ? 'All Perfect' : 'Full Combo';
  fcEl.classList.toggle('hidden', !fc);
  $('res-new-best').classList.toggle('hidden', !newBest);
  const stars = { C: 1, B: 2, A: 3, S: 4, 'S+': 5 }[rank];
  const elStars = $('res-stars');
  elStars.classList.toggle('gold', stars === 5);
  elStars.querySelectorAll('.hud-star').forEach((st, i) => st.classList.toggle('on', i < stars));
  $('res-acc').textContent = `${acc.toFixed(2)}%`;
  $('res-combo').textContent = combo.toLocaleString();
  $('res-score').textContent = score.toLocaleString();
  ['perfect', 'great', 'good', 'miss'].forEach((k, i) => { $(`res-${k}`).textContent = counts[i].toLocaleString(); });
  const rankEl = $('res-rank');
  rankEl.textContent = rank;
  rankEl.classList.remove('stamp-in');
  app._setScreen('results');
  win.requestAnimationFrame(() => rankEl.classList.add('stamp-in'));
}

function showCalibrate(taps, offsetMs) {
  app._setScreen('settings');
  $('sync-modal').classList.remove('hidden');
  doc.querySelectorAll('#sync-dots .sync-dot').forEach((d, i) => d.classList.toggle('filled', i < taps));
  const res = $('sync-result');
  res.textContent = offsetMs === null ? 'Keep tapping…' : `${offsetMs > 0 ? '+' : ''}${offsetMs} ms`;
  res.classList.toggle('pending', offsetMs === null);
  $('btn-sync-apply').disabled = offsetMs === null;
}

function showSelect(id, density, { best = null, rehearsal = false, error = null } = {}) {
  app.showRehearsal = rehearsal;
  $('rehearsal-toggle').checked = rehearsal;
  const key = `${id}:${density}`;
  if (best) app.bests[key] = best;
  else delete app.bests[key];
  app.density = density;
  app._setScreen('select');
  app._setWheelIndex(wheelIndexOf(id), false, true);
  if (error) {
    $('lobby-error').textContent = error;
    $('lobby-error').classList.remove('hidden');
  }
}

// ---------------------------------------------------------------------------------------------------------------
// the screens
// ---------------------------------------------------------------------------------------------------------------

const SCREENS = [
  { group: 'Menus', id: 'title', label: 'Title', run: () => app._setScreen('title') },
  { group: 'Menus', id: 'menu', label: 'Main menu', run: () => { app.menuIndex = 0; app._setScreen('menu'); } },
  {
    group: 'Menus', id: 'select-best', label: 'Song select · Hard, with a record',
    run: () => showSelect('jupiter', 'more', { best: { score: 912340, acc: 97.42, rank: 'S', fc: true } }),
  },
  { group: 'Menus', id: 'select-new', label: 'Song select · Easy, no record yet', run: () => showSelect('mars', 'fewer') },
  { group: 'Menus', id: 'select-custom', label: 'Song select · custom track', run: () => showSelect('__custom__', 'more') },
  {
    group: 'Menus', id: 'select-error', label: 'Song select · load error',
    run: () => showSelect('ride', 'more', { error: 'Could not load ./audio/ride.mp3 (HTTP 404). Drop any local MP3/M4A/WAV file to play!' }),
  },
  { group: 'Menus', id: 'select-rehearsal', label: 'Song select · Rehearsal on', run: () => showSelect('maslanka4', 'more', { rehearsal: true }) },
  { group: 'Menus', id: 'settings', label: 'Settings', run: () => { app.settingsIndex = 1; app._setScreen('settings'); } },
  { group: 'Menus', id: 'calibrate', label: 'Calibrate (mid-tapping)', run: () => showCalibrate(5, null) },
  { group: 'Menus', id: 'calibrate-done', label: 'Calibrate (eight taps, done)', run: () => showCalibrate(8, 42) },
  {
    group: 'Loading', id: 'loading', label: 'Reading the score',
    run: () => {
      app._setScreen('analyzing');
      $('analysis-status-text').textContent = 'Decoding concert waveform...';
      $('analysis-progress-fill').style.width = '62%';
    },
  },
  { group: 'Playing', id: 'play-hard', label: 'Jupiter · Hard, Perfect', run: () => showPlaying('jupiter', 'more', { wantHold: true }) },
  {
    group: 'Playing', id: 'play-great', label: 'Arabesque · Hard, Great',
    run: () => showPlaying('arabesque', 'more', { judgment: 'great', combo: 87, acc: 95.1, score: 188420 }),
  },
  {
    group: 'Playing', id: 'play-miss', label: 'Sevens · Hard, Miss',
    run: () => showPlaying('sevens', 'more', { judgment: 'miss', combo: 0, acc: 91.4, score: 140210 }),
  },
  { group: 'Playing', id: 'play-ghost', label: 'Mercury · Hard, ghost keys', run: () => showPlaying('mercury', 'more', { wantGhost: true, combo: 356 }) },
  {
    group: 'Playing', id: 'play-easy', label: 'Mars · Easy',
    run: () => showPlaying('mars', 'fewer', { judgment: 'good', combo: 42, acc: 96.2, score: 61300 }),
  },
  {
    group: 'Playing', id: 'pause', label: 'Paused (Intermission)',
    run: async () => {
      await showPlaying('jupiter', 'more', { judgment: null, pause: true, wantHold: true });
    },
  },
  {
    group: 'Results', id: 'results-top', label: 'Results · S+, all perfect, new best',
    run: () => showResults({ id: 'jupiter', density: 'more', rank: 'S+', acc: 99.62, combo: 1264, score: 1186400, counts: [1251, 13, 0, 0], fc: 'pure', newBest: true }),
  },
  {
    group: 'Results', id: 'results-fc', label: 'Results · S, full combo',
    run: () => showResults({ id: 'arabesque', density: 'more', rank: 'S', acc: 95.88, combo: 1025, score: 902150, counts: [904, 101, 20, 0], fc: 'fc', newBest: false }),
  },
  {
    group: 'Results', id: 'results-low', label: 'Results · B, with misses',
    run: () => showResults({ id: 'mercury', density: 'more', rank: 'B', acc: 79.31, combo: 188, score: 611900, counts: [802, 263, 121, 111], fc: null, newBest: false }),
  },
];

// ---------------------------------------------------------------------------------------------------------------
// rail: list, pager, notes
// ---------------------------------------------------------------------------------------------------------------

function renderList() {
  listEl.innerHTML = '';
  let group = null;
  SCREENS.forEach((s, i) => {
    if (s.group !== group) {
      group = s.group;
      const g = document.createElement('div');
      g.className = 'screen-group';
      g.textContent = group;
      listEl.appendChild(g);
    }
    const b = document.createElement('button');
    b.type = 'button';
    b.id = `screen-${s.id}`;
    b.className = 'screen-item';
    b.innerHTML = `<span class="screen-num">${i + 1}</span><span>${s.label}</span><span class="note-dot"></span>`;
    b.addEventListener('click', () => go(i));
    listEl.appendChild(b);
  });
  syncList();
}

function syncList() {
  Array.from(listEl.querySelectorAll('.screen-item')).forEach((b, i) => {
    b.classList.toggle('active', i === current);
    b.classList.toggle('has-note', Boolean((notes[SCREENS[i].id] || '').trim()));
  });
  document.getElementById('pager-count').textContent = `${current + 1} / ${SCREENS.length}`;
  document.getElementById('note-target').textContent = SCREENS[current].label;
  noteBox.value = notes[SCREENS[current].id] || '';
}

async function go(i) {
  current = (i + SCREENS.length) % SCREENS.length;
  history.replaceState(null, '', `#${SCREENS[current].id}`);
  syncList();
  if (!app) return;
  resetCommon();
  try {
    await SCREENS[current].run();
  } catch (err) {
    console.error(err);
  }
}

noteBox.addEventListener('input', () => {
  notes[SCREENS[current].id] = noteBox.value;
  localStorage.setItem(NOTES_KEY, JSON.stringify(notes));
  syncList();
});

document.getElementById('btn-copy-notes').addEventListener('click', async () => {
  const text = SCREENS.filter((s) => (notes[s.id] || '').trim())
    .map((s, _i) => `${SCREENS.indexOf(s) + 1}. ${s.label}: ${notes[s.id].trim()}`)
    .join('\n');
  const status = document.getElementById('copy-status');
  try {
    await navigator.clipboard.writeText(text || '(no notes yet)');
    status.textContent = text ? 'Copied' : 'No notes yet';
  } catch (_e) {
    status.textContent = 'Copy failed';
  }
  setTimeout(() => { status.textContent = ''; }, 1800);
});

document.getElementById('btn-clear-notes').addEventListener('click', () => {
  const n = SCREENS.filter((s) => (notes[s.id] || '').trim()).length;
  if (!n || !confirm(`Clear notes on ${n} screen${n === 1 ? '' : 's'}?`)) return;
  Object.keys(notes).forEach((k) => delete notes[k]);
  localStorage.setItem(NOTES_KEY, JSON.stringify(notes));
  syncList();
});

document.getElementById('btn-prev').addEventListener('click', () => go(current - 1));
document.getElementById('btn-next').addEventListener('click', () => go(current + 1));
document.addEventListener('keydown', (e) => {
  if (e.target === noteBox || e.target.tagName === 'SELECT') return;
  if (e.key === 'ArrowLeft') go(current - 1);
  if (e.key === 'ArrowRight') go(current + 1);
});

// ---------------------------------------------------------------------------------------------------------------
// frame size
// ---------------------------------------------------------------------------------------------------------------

const sizeSel = document.getElementById('size-select');
sizeSel.value = localStorage.getItem('cm-screen-size') || 'fit';

function layoutFrame() {
  const v = sizeSel.value;
  if (v === 'fit') {
    wrap.className = 'frame-wrap fit';
    wrap.style.width = '';
    wrap.style.height = '';
    wrap.style.transform = '';
  } else {
    const [w, h] = v.split('x').map(Number);
    const box = stageEl.getBoundingClientRect();
    const scale = Math.min(1, (box.width - 40) / w, (box.height - 40) / h);
    wrap.className = 'frame-wrap';
    wrap.style.width = `${w}px`;
    wrap.style.height = `${h}px`;
    wrap.style.transform = `scale(${scale})`;
  }
}

sizeSel.addEventListener('change', () => {
  localStorage.setItem('cm-screen-size', sizeSel.value);
  layoutFrame();
  // canvases redraw at the new size
  setTimeout(() => go(current), 120);
});
window.addEventListener('resize', layoutFrame);
layoutFrame();

// ---------------------------------------------------------------------------------------------------------------
// boot: wait for the game, silence it, freeze its controls
// ---------------------------------------------------------------------------------------------------------------

frame.addEventListener('load', () => {
  win = frame.contentWindow;
  doc = frame.contentDocument;
  const wait = setInterval(() => {
    if (!win.__cmApp) return;
    clearInterval(wait);
    app = win.__cmApp;
    // no sound: UI blips and the song-select preview are off
    app._uiSound = () => {};
    app._schedulePreview = () => {};
    app._startPreview = () => {};
    // no input: keys and clicks inside the frame don't drive the game (arrows still flip screens)
    const stop = (e) => {
      if (e.type === 'keydown' && (e.key === 'ArrowLeft' || e.key === 'ArrowRight')) go(current + (e.key === 'ArrowRight' ? 1 : -1));
      e.stopImmediatePropagation();
      e.preventDefault();
    };
    ['keydown', 'keyup', 'click', 'mousedown', 'pointerdown', 'wheel'].forEach((t) => win.addEventListener(t, stop, true));
    document.getElementById('loading').classList.add('hidden');
    const fromHash = SCREENS.findIndex((s) => `#${s.id}` === location.hash);
    // (give the song list and ratings a moment to load)
    setTimeout(() => go(fromHash >= 0 ? fromHash : 0), 400);
  }, 50);
});

renderList();
