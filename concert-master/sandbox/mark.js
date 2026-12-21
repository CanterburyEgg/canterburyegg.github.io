/**
 * CONCERT MASTER — Mark: listen through a song and hold a key while a section is playing, to tell which section plays
 * what in a recording whose band score we don't have (user, Dec 21: Mercury is Merlin Patterson's band transcription,
 * our score Holst's orchestral one). B = the section has the main line, N = it plays something else (a held chord, a
 * figure underneath). Marking over earlier marks replaces them. Marks are kept per song and part in localStorage;
 * Copy puts them on the clipboard as JSON for the chart builder (scripts/<song>_sections.txt).
 */
const { BUILTIN_REPERTOIRE } = await import(`../repertoire.js?t=${Date.now()}`);

const KEY_KIND = { KeyB: 'B', KeyN: 'N' };
const STORE = 'cm_mark_v1';
const ZOOM_SPAN = 20; // seconds shown in the close-up

const els = Object.fromEntries(['song', 'part', 'play', 'clock', 'timeline', 'zoom', 'copy', 'clear', 'status', 'list']
  .map((id) => [id, document.getElementById(id)]));
const resolveUrl = (u) => (/^https?:\/\//i.test(u) ? u : `../${u.replace(/^\.\//, '')}`);
const offset = (() => {
  try {
    const v = localStorage.getItem('cm_sandbox_offset_ms_v1');
    return (v === null ? 15 : Number(v) || 0) / 1000; // (the sandbox's own audio offset)
  } catch (_e) {
    return 0.015;
  }
})();

const audio = new Audio();
audio.preload = 'auto';
let marks = [];
let noteTimes = [];
const holding = {}; // kind -> start time
const songTime = () => Math.max(0, audio.currentTime - offset);
const fmt = (t) => `${Math.floor(t / 60)}:${(t % 60).toFixed(1).padStart(4, '0')}`;

function loadAll() {
  try {
    return JSON.parse(localStorage.getItem(STORE) || '{}');
  } catch (_e) {
    return {};
  }
}
const storeKey = () => `${els.song.value}.${els.part.value}`;
function save() {
  const all = loadAll();
  all[storeKey()] = marks;
  localStorage.setItem(STORE, JSON.stringify(all));
}

function addMark(a, b, kind) {
  if (b - a < 0.08) return;
  // (a redo replaces whatever was marked there before)
  const out = [];
  for (const [s, e, k] of marks) {
    if (e <= a || s >= b) out.push([s, e, k]);
    else {
      if (s < a) out.push([s, a, k]);
      if (e > b) out.push([b, e, k]);
    }
  }
  out.push([+a.toFixed(3), +b.toFixed(3), kind]);
  marks = out.filter(([s, e]) => e - s >= 0.05).sort((x, y) => x[0] - y[0]);
  save();
  renderList();
}

function renderList() {
  els.list.innerHTML = '';
  marks.forEach(([s, e, k], i) => {
    const li = document.createElement('li');
    li.className = k === 'B' ? 'main' : '';
    li.textContent = `${fmt(s)}–${fmt(e)} ${k === 'B' ? 'main' : 'other'}`;
    const x = document.createElement('button');
    x.type = 'button';
    x.textContent = '×';
    x.title = 'Remove';
    x.addEventListener('click', () => {
      marks.splice(i, 1);
      save();
      renderList();
    });
    li.append(x);
    li.addEventListener('dblclick', () => (audio.currentTime = Math.max(0, s - 2 + offset)));
    els.list.append(li);
  });
  els.status.textContent = '';
}

function sizeCanvas(cv) {
  const r = cv.getBoundingClientRect();
  const dpr = window.devicePixelRatio || 1;
  // (the CSS height is fixed; the canvas's own size is set once per change -- reading the height attribute back after
  // setting it doubled it every frame on a 2x screen until the tab crashed)
  cv.dataset.h ||= cv.getAttribute('height');
  const w = Math.round(r.width * dpr);
  const h = Math.round(Number(cv.dataset.h) * dpr);
  if (cv.width !== w) cv.width = w;
  if (cv.height !== h) cv.height = h;
  return dpr;
}

function drawRange(cv, t0, t1, ticks) {
  const dpr = sizeCanvas(cv);
  const ctx = cv.getContext('2d');
  const W = cv.width;
  const H = cv.height;
  const x = (t) => ((t - t0) / (t1 - t0)) * W;
  ctx.clearRect(0, 0, W, H);
  if (ticks) {
    ctx.fillStyle = 'hsla(40, 30%, 94%, 0.22)';
    for (const t of noteTimes) if (t >= t0 && t <= t1) ctx.fillRect(x(t), H * 0.72, Math.max(1, dpr), H * 0.2);
  }
  const all = [...marks];
  const now = songTime();
  for (const k in holding) all.push([holding[k], now, k]);
  for (const [s, e, k] of all) {
    if (e < t0 || s > t1) continue;
    ctx.fillStyle = k === 'B' ? 'hsla(44, 90%, 72%, 0.85)' : 'hsla(196, 60%, 62%, 0.6)';
    ctx.fillRect(x(s), H * 0.12, Math.max(2, x(e) - x(s)), H * 0.5);
  }
  ctx.fillStyle = 'hsl(40, 30%, 94%)';
  ctx.fillRect(x(now) - dpr, 0, 2 * dpr, H);
}

function frame() {
  const dur = audio.duration || 1;
  drawRange(els.timeline, 0, dur, true);
  const now = songTime();
  drawRange(els.zoom, now - ZOOM_SPAN * 0.35, now + ZOOM_SPAN * 0.65, true);
  els.clock.textContent = fmt(now);
  els.play.textContent = audio.paused ? 'Play' : 'Pause';
  requestAnimationFrame(frame);
}

function seekFromCanvas(cv, ev, t0, t1) {
  const r = cv.getBoundingClientRect();
  audio.currentTime = Math.max(0, t0 + ((ev.clientX - r.left) / r.width) * (t1 - t0) + offset);
}

async function loadSong() {
  const track = BUILTIN_REPERTOIRE.find((t) => t.id === els.song.value);
  // (the whole file first, as the sandbox does: the local server doesn't serve byte ranges, so seeking a streamed file
  // jumps back to 0)
  els.status.textContent = 'Loading…';
  try {
    const blob = await (await fetch(resolveUrl(track.url))).blob();
    if (audio.src.startsWith('blob:')) URL.revokeObjectURL(audio.src);
    audio.src = URL.createObjectURL(blob);
  } catch (_e) {
    audio.src = resolveUrl(track.url);
  }
  els.status.textContent = '';
  marks = loadAll()[storeKey()] || [];
  renderList();
  noteTimes = [];
  try {
    const sc = await (await fetch(`${resolveUrl(track.sidecarUrl.split('?')[0])}?t=${Date.now()}`, { cache: 'no-store' })).json();
    noteTimes = (sc.melodyNotes || []).map((r) => r[0]);
  } catch (_e) {
    /* no note ticks */
  }
}

for (const t of BUILTIN_REPERTOIRE.filter((t) => t.url)) {
  const o = document.createElement('option');
  o.value = t.id;
  o.textContent = t.title;
  els.song.append(o);
}
els.song.value = BUILTIN_REPERTOIRE.some((t) => t.id === 'mercury') ? 'mercury' : els.song.value;
els.song.addEventListener('change', loadSong);
els.part.addEventListener('change', () => {
  marks = loadAll()[storeKey()] || [];
  renderList();
});
els.play.addEventListener('click', () => (audio.paused ? audio.play() : audio.pause()));
els.timeline.addEventListener('click', (ev) => seekFromCanvas(els.timeline, ev, 0, audio.duration || 1));
els.zoom.addEventListener('click', (ev) => {
  const now = songTime();
  seekFromCanvas(els.zoom, ev, now - ZOOM_SPAN * 0.35, now + ZOOM_SPAN * 0.65);
});
els.copy.addEventListener('click', async () => {
  const text = JSON.stringify({ song: els.song.value, part: els.part.value, offsetMs: Math.round(offset * 1000), marks });
  try {
    await navigator.clipboard.writeText(text);
    els.status.textContent = 'Copied';
  } catch (_e) {
    window.prompt('Copy:', text);
  }
});
els.clear.addEventListener('click', () => {
  if (!marks.length || !window.confirm('Clear every mark for this song and part?')) return;
  marks = [];
  save();
  renderList();
});

window.addEventListener('keydown', (ev) => {
  if (ev.target instanceof HTMLSelectElement) return;
  const kind = KEY_KIND[ev.code];
  if (kind) {
    ev.preventDefault();
    if (!ev.repeat && holding[kind] === undefined) holding[kind] = songTime();
  } else if (ev.code === 'Space') {
    ev.preventDefault();
    audio.paused ? audio.play() : audio.pause();
  } else if (ev.code === 'ArrowLeft' || ev.code === 'ArrowRight') {
    ev.preventDefault();
    audio.currentTime = Math.max(0, audio.currentTime + (ev.code === 'ArrowLeft' ? -5 : 5));
  }
});
window.addEventListener('keyup', (ev) => {
  const kind = KEY_KIND[ev.code];
  if (!kind || holding[kind] === undefined) return;
  const a = holding[kind];
  delete holding[kind];
  addMark(Math.min(a, songTime()), Math.max(a, songTime()), kind);
});

await loadSong();
requestAnimationFrame(frame);
