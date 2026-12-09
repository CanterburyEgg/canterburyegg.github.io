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

async function showPlaying(id, density, { miss = false, combo = 214, pace = 2.6, pause = false, wantGhost = false, wantHold = false, earned = null, trill = false } = {}) {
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
  // (mock trills: the hold being played and the next hold coming get the key above as their tapped key)
  if (trill) {
    const lanes = chart.mode.lanes;
    const partner = (lane) => (lane >= lanes - 1 ? lane - 1 : lane + 1);
    const holds = chart.notes.filter((n) => n.type === 'hold' && n.lane >= 0 && n.lane < lanes && !n.isChordPartner && n.endTime > T);
    const held = holds.find((n) => n.holding);
    // (the next one must start on screen, so its tr sign and band are visible: prefer a longer hold, else any)
    const onScreen = holds.filter((n) => n.time > T + 0.25 && n.time < T + app.approachTime * 0.7 && n !== holds.find((h) => h.holding));
    let next = onScreen.find((n) => n.endTime - n.time >= 0.6) || onScreen[0];
    if (!next) {
      // (no hold coming: turn the next tap on screen into one, just for the mock)
      next = chart.notes.find((n) => n.type === 'tap' && n.lane >= 0 && n.lane < lanes && !n.isChordPartner && n.time > T + 0.4 && n.time < T + app.approachTime * 0.6);
      if (next) { next.type = 'hold'; next.endTime = next.time + 1.2; }
    }
    [held, next].forEach((n) => { if (n) n.trill = { lane: partner(n.lane), rate: 6, start: n.time + 0.15 }; });
  }
  app.activeTrackData = { features, title, composer, buffer: null };
  app.activeChart = chart;
  app.activeDensity = density;
  app.density = density;
  app.activeSongId = id;
  app.pressedLanes = new Array(chart.mode.lanes + 2).fill(false);
  chart.notes.forEach((n) => { if (n.holding && n.lane >= 0) app.pressedLanes[n.lane] = true; });
  app._getJudgedSongTime = () => T;

  // the score so far: playing at `pace` x the base score, this far through the song
  app.baseScore = app._baseScore(chart);
  const played = chart.notes.filter((n) => n.lane >= 0 && n.time < T).length;
  const all = chart.notes.filter((n) => n.lane >= 0).length;
  app.stats = { ...app._freshStats(), combo, maxCombo: Math.max(combo, 120), hit: played - (miss ? 6 : 0), miss: miss ? 6 : 0, total: all,
    score: Math.round((earned ?? pace * (played / Math.max(1, all))) * app.baseScore) };
  $('hud-title').textContent = title;
  $('hud-subtitle').innerHTML = `${composer} · <span class="hud-diff ${density === 'more' ? 'hard' : 'easy'}">${density === 'more' ? 'Hard' : 'Easy'}</span>`;
  $('time-total').textContent = app._formatTime(features.duration);
  $('time-current').textContent = app._formatTime(T);
  app._runBest = null;
  app._newBestShown = false;
  $('hud-new-best').classList.remove('show');
  app._updateHudStats();

  app._setScreen('paused');
  if (!pause) $('pause-modal').classList.add('hidden');
  const j = $('hud-judgment');
  j.className = miss ? 'judgment-text show judgment-miss' : 'judgment-text';
  j.textContent = miss ? 'Miss' : '';

  await nextFrame();
  app._drawTimelineScrubber(T);
  // keep the strike line alive: the held lane glows, and a hit lands on the beat now and then
  const held = chart.notes.find((n) => n.holding && !n.isChordPartner);
  const pulse = () => {
    if (held) app.stage.laneBeams[held.lane] = 0.9;
    if (!pause && !miss) {
      const lane = held ? (held.lane + 2) % chart.mode.lanes : 1;
      app.stage.triggerHitEffect({ lane, totalLanes: chart.mode.lanes, judgment: 'perfect' });
    }
  };
  pulse();
  every(pulse, 900);
}

// run a HUD update as if the song were playing, so the pulses and the New Best bubble fire (the chime stays quiet)
function live(fn) {
  const state = app.screenState;
  const sound = app._uiSound;
  app.screenState = 'playing';
  app._uiSound = () => {};
  try { fn(); } finally { app.screenState = state; app._uiSound = sound; }
}

// the score climbs through the third star until the fourth lands (loops)
async function showStarUp() {
  await showPlaying('jupiter', 'more', { wantHold: true, combo: 214, earned: 0.86 });
  const steps = [0.86, 0.94, 1.02, 1.1, 1.17, 1.22, 1.22, 1.22];
  let i = 0;
  every(() => {
    i = (i + 1) % steps.length;
    if (i === 0) app._hudLevel = undefined; // (back to the start without a pulse)
    app.stats.score = Math.round(steps[i] * app.baseScore);
    live(() => app._updateHudStats());
  }, 650);
}

// the ring fills to the next step, then x2 lands (loops)
async function showMultUp() {
  await showPlaying('arabesque', 'more', { combo: 16, pace: 2.0 });
  let combo = 16;
  every(() => {
    combo = combo >= 30 ? 16 : combo + 1;
    if (combo === 16) app._hudMult = undefined;
    app.stats.combo = combo;
    live(() => app._updateHudStats());
  }, 260);
}

// the ring fills to the top step, x3 lands and the highlight starts spinning (loops)
async function showMultTop() {
  await showPlaying('jupiter', 'more', { wantHold: true, combo: 40, pace: 2.6 });
  let combo = 40;
  every(() => {
    combo = combo >= 56 ? 40 : combo + 1;
    if (combo === 40) app._hudMult = undefined;
    app.stats.combo = combo;
    live(() => app._updateHudStats());
  }, 260);
}

// the score passes the record: the bubble swipes up, waits, swipes away (loops)
async function showNewBest() {
  await showPlaying('jupiter', 'more', { wantHold: true, combo: 214, pace: 2.85 });
  const fire = () => {
    app._runBest = app.stats.score - 50;
    app._newBestShown = false;
    live(() => app._updateHudStats());
  };
  later(fire, 400);
  every(fire, 4200);
}

async function showResults({ id, density, ratio, total, misses, streak, newBest }) {
  const { sc, title, composer } = await loadTrack(id);
  const chart = buildChart(hydrateSidecarFeatures(sc, null), { keyMode: app.keyModeId, density });
  const base = app._baseScore(chart);
  const score = Math.round(ratio * base);
  const { stars, virtuoso } = app._starsFor(score, base, density);
  $('res-title').textContent = title;
  $('res-sub').textContent = composer;
  const diff = $('res-diff');
  diff.textContent = density === 'more' ? 'Hard' : 'Easy';
  diff.className = `hud-diff ${density === 'more' ? 'hard' : 'easy'}`;
  app._paintStars($('res-stars'), stars, virtuoso);
  $('res-score').textContent = score.toLocaleString();
  $('res-hit').textContent = (total - misses).toLocaleString();
  $('res-hit-pct').textContent = `${(((total - misses) / total) * 100).toFixed(1)}%`;
  $('res-streak').textContent = streak.toLocaleString();
  $('res-fc').classList.toggle('hidden', misses > 0);
  doc.querySelector('.results-card').classList.toggle('no-chip', misses > 0);
  $('res-new-best').classList.toggle('hidden', !newBest);
  app._setScreen('results');
  const wrap = $('res-stars-wrap');
  wrap.classList.remove('draw-in');
  win.requestAnimationFrame(() => wrap.classList.add('draw-in'));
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

function showSelect(id, density, { best = null, rehearsal = false, error = null, part = 'full' } = {}) {
  app.showRehearsal = rehearsal;
  $('rehearsal-toggle').checked = rehearsal;
  app.part = part;
  const key = app._bestKey(id, density, part);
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
    run: () => showSelect('jupiter', 'more', { best: { score: 248660, stars: 5, virtuoso: true, pct: 100, fc: true } }),
  },
  { group: 'Menus', id: 'select-new', label: 'Song select · Easy, no record yet', run: () => showSelect('mars', 'fewer') },
  { group: 'Menus', id: 'select-custom', label: 'Song select · custom track', run: () => showSelect('__custom__', 'more') },
  {
    group: 'Menus', id: 'select-error', label: 'Song select · load error',
    run: () => showSelect('ride', 'more', { error: 'Could not load ./audio/ride.mp3 (HTTP 404). Drop any local MP3/M4A/WAV file to play!' }),
  },
  { group: 'Menus', id: 'select-rehearsal', label: 'Song select · Rehearsal on', run: () => showSelect('maslanka4', 'more', { rehearsal: true }) },
  { group: 'Menus', id: 'select-part', changed: true, label: 'Song select · Sevens, Upper Brass part', run: () => showSelect('sevens', 'more', { part: 'upper-brass', best: { score: 61240, stars: 3, virtuoso: false, pct: 94.2, fc: false } }) },
  { group: 'Menus', id: 'select-part-new', changed: true, label: 'Song select · Sevens, Percussion, no record', run: () => showSelect('sevens', 'fewer', { part: 'percussion' }) },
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
  { group: 'Playing', id: 'play-trill', label: 'Trill (mock): hold plus taps on the key above', run: () => showPlaying('jupiter', 'more', { wantHold: true, combo: 214, pace: 2.6, trill: true }) },
  { group: 'Playing', id: 'play-starup', label: 'Stars filling, fourth star lands', run: showStarUp },
  { group: 'Playing', id: 'play-multup', label: 'Multiplier ring filling to x2', run: showMultUp },
  { group: 'Playing', id: 'play-multtop', label: 'Multiplier reaching x3', run: showMultTop },
  { group: 'Playing', id: 'play-newbest', label: 'New Best bubble', run: showNewBest },
  { group: 'Playing', id: 'play-hard', label: 'Jupiter · Hard, x3 streak', run: () => showPlaying('jupiter', 'more', { wantHold: true, combo: 214, pace: 2.85 }) },
  { group: 'Playing', id: 'play-virtuoso', label: 'Jupiter · Hard, Virtuoso reached', run: () => showPlaying('jupiter', 'more', { wantHold: true, combo: 1180, earned: 2.8 }) },
  {
    group: 'Playing', id: 'play-great', label: 'Arabesque · Hard, x2 streak',
    run: () => showPlaying('arabesque', 'more', { combo: 31, pace: 2.0 }),
  },
  {
    group: 'Playing', id: 'play-miss', label: 'Sevens · Hard, Miss',
    run: () => showPlaying('sevens', 'more', { miss: true, combo: 0, pace: 1.5 }),
  },
  { group: 'Playing', id: 'play-ghost', label: 'Mercury · Hard, ghost keys', run: () => showPlaying('mercury', 'more', { wantGhost: true, combo: 356 }) },
  {
    group: 'Playing', id: 'play-easy', label: 'Mars · Easy, x1',
    run: () => showPlaying('mars', 'fewer', { combo: 9, pace: 1.1 }),
  },
  {
    group: 'Playing', id: 'pause', label: 'Paused (Intermission)',
    run: async () => {
      await showPlaying('jupiter', 'more', { pause: true, wantHold: true });
    },
  },
  {
    group: 'Results', id: 'results-top', label: 'Results · Virtuoso, full combo, new best',
    run: () => showResults({ id: 'jupiter', density: 'more', ratio: 2.97, total: 1287, misses: 0, streak: 1287, newBest: true }),
  },
  {
    group: 'Results', id: 'results-fc', label: 'Results · 5 stars, a few misses',
    run: () => showResults({ id: 'arabesque', density: 'more', ratio: 2.45, total: 1073, misses: 9, streak: 402, newBest: false }),
  },
  {
    group: 'Results', id: 'results-low', label: 'Results · 3 stars',
    run: () => showResults({ id: 'mercury', density: 'more', ratio: 1.35, total: 1299, misses: 81, streak: 188, newBest: false }),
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
    b.innerHTML = `<span class="screen-num">${i + 1}</span><span>${s.label}${s.changed ? ' <span class="changed-star" title="Changed this round">★</span>' : ''}</span><span class="note-dot"></span>`;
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
