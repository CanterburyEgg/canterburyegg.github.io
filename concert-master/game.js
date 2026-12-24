/**
 * CONCERT MASTER — Main Game Loop, Menus, Input Judge, Repertoire Loader & UI Controller
 */

import {
  KEY_MODES,
  extractTrackFeatures,
  hydrateSidecarFeatures,
  buildChart,
  ConcertAudioController,
} from './audio-engine.js?v=cm520';
import { StageRenderer } from './stage-renderer.js?v=cm520';
import { BUILTIN_REPERTOIRE } from './repertoire.js?v=cm520';


const DIFFICULTY_LABELS = { fewer: 'Easy', more: 'Hard' };
// Section charts (scripts/sections.py): a song's track entry lists its parts; 'full' is the whole-band chart
const PART_LABELS = { full: 'Full', 'upper-winds': 'Upper Winds', 'upper-brass': 'Upper Brass', 'low-winds': 'Low Winds', percussion: 'Percussion', strings: 'Strings' };
const REST_MIN = 4; // seconds: a rest this long shows the Rest marker
const MENU_SCREENS = ['title', 'menu', 'select', 'settings'];
const PREVIEW_LENGTH = 15; // seconds of looping preview on Song Select (the most exciting 15s of the piece)
const PREVIEW_EDGE = 30; // ...never from the first or last 30s
const PREVIEW_LEAD_SILENCE = 1500; // ms of silence before a preview starts
const PREVIEW_GAP_SILENCE = 3500; // ms of silence between the preview fading out and fading back in
const PREVIEW_FADE_IN = 1500; // ms
const PREVIEW_FADE_OUT = 2000; // ms (inside the 15s)
const PREVIEW_VOLUME = 0.55;

// Scoring (Dec 8 redesign): a note is hit or missed, inside one window per difficulty (Hard = the old Great window,
// Easy = the old Good window). Every note is worth the same; a streak multiplier steps x1 -> x2 -> x3 every 16 notes in
// a row. Holds: the press is a note, then points for every second held. Stars compare the score with the song's base
// score (every note at x1, every hold held to the end); the top tier is Virtuoso.
const HIT_WINDOW = { more: 0.095, fewer: 0.138 };
const NOTE_POINTS = 50;
const HOLD_POINTS_PER_SEC = 25;
const STREAK_STEP = 24; // (user, Dec 8: x3 at 32 in a row came "a bit too fast"; now x2 at 24, x3 at 48)
const MAX_MULTIPLIER = 3;
// (the first star comes quickly, then each gap is wider than the last, Virtuoso's too -- user, Dec 18: "the first star
// should come quickly, then the gaps between stars should increase as you go along. That includes the 5+ rating."
// Gaps 0.3, 0.4, 0.5, 0.6, 0.7; a perfect run scores 2.76-2.96x the base, so Virtuoso stays in reach on every chart)
const STAR_RATIOS = [0.2, 0.5, 0.9, 1.4, 2.0];
const VIRTUOSO_RATIO = 2.7;
const KEY_BOUNCE = 0.05; // a repeat press this soon after a hit on the same key is ignored
const BESTS_KEY = 'concertmaster_bests_v2'; // (v2: the new scoring; v1 bests were on the old scale and are dropped)

class ConcertMasterApp {
  constructor() {
    this.audio = new ConcertAudioController();
    this.stage = new StageRenderer(document.getElementById('stage-canvas'));

    // Player settings — Concert Master plays exclusively on D F J K (Easy = Fewer Notes, Hard = More Notes)
    this.keyModeId = '4k';
    this.density = 'more';
    this.part = 'full';
    this.approachTime = 1.38; // seconds from horizon to strike line
    this.audioOffsetMs = 0;

    // Selected track & cached analysis
    this.selectedSource = { type: 'builtin', track: BUILTIN_REPERTOIRE[0] };
    this.featureCache = new Map(); // cacheKey -> { buffer, features, title, composer }
    this.sidecarCache = new Map(); // track.id -> parsed sidecar JSON
    this.activeTrackData = null;
    this.activeChart = null;
    this.activeSongId = null; // builtin id of the song currently being played (null for custom files)
    this.activeDensity = 'more';

    // Menu state
    this.screenState = 'title'; // 'title' | 'menu' | 'select' | 'settings' | 'analyzing' | 'playing' | 'paused' | 'results'
    this.menuIndex = 0;
    this.settingsIndex = 0;
    this.pauseIndex = 0;
    this.wheelIndex = 0;
    this.showRehearsal = false;
    this.customFile = null;
    this.ratings = {};
    this.bests = {};
    this.syncReturnScreen = null;

    // Song Select looping preview
    this.previewEl = null;
    this.previewTrackId = null;
    this.previewTimer = null;
    this.previewFadeRaf = null;
    this.previewWindowCache = new Map();

    // Live gameplay state
    this.pressedLanes = new Array(8).fill(false);
    this.scanCursor = 0;

    // Score & accuracy state
    this.stats = this._freshStats();
    this.sectionAccuracyBuckets = new Array(48).fill(null).map(() => ({ sum: 0, count: 0 }));
    this.recentHitDeltasMs = [];
    this.judgmentTimer = null;

    // Tap-to-Sync Metronome Calibrator state
    this.syncActive = false;
    this.syncBeatPeriod = 0.75; // 80 BPM -> 750ms between woodblock clicks
    this.syncAnchorCtxTime = 0;
    this.syncNextBeatIndex = 0;
    this.syncSchedulerId = null;
    this.syncTapOffsetsMs = [];
    this.syncDetectedMs = 0;

    this._loadSavedPrefs();
    this._loadBests();
    this._bindDOM();
    this._applySavedPrefsToInputs();
    this._setScreen('title');
    this._loadRatings();
    this._probeBuiltinSidecars();

    window.addEventListener('resize', () => this.stage.resize());
    this._lastFrameTs = performance.now();
    requestAnimationFrame((ts) => this._loop(ts));
  }

  _freshStats() {
    return {
      score: 0,
      combo: 0,
      maxCombo: 0,
      hit: 0,
      miss: 0,
      total: 0,
    };
  }

  _multiplier() {
    return Math.min(MAX_MULTIPLIER, 1 + Math.floor(this.stats.combo / STREAK_STEP));
  }

  // the song's base score: every note at x1, every hold held to the end
  _baseScore(chart) {
    let base = 0;
    for (const n of chart.notes) {
      if (n.lane < 0) continue;
      base += NOTE_POINTS;
      if (n.type === 'hold') base += HOLD_POINTS_PER_SEC * Math.max(0, n.endTime - n.time);
      if (n.trill) base += NOTE_POINTS * n.trill.target; // (a trill's target taps, at x1)
      if (n.roll) base += NOTE_POINTS * n.roll.target; // (a roll's target taps, at x1)
    }
    return Math.max(1, base);
  }

  // stars (0-5) and Virtuoso from score / base score (Virtuoso is Hard only: user, Dec 8, "easy mode shouldn't have
  // Virtuoso as a possibility")
  _starsFor(score, base, density = this.activeDensity) {
    const r = score / Math.max(1, base);
    return { stars: STAR_RATIOS.filter((x) => r >= x).length, virtuoso: density === 'more' && r >= VIRTUOSO_RATIO };
  }

  // how far the score is from the current star level to the next one (0-1; 0 once all five are earned)
  _starProgress(score, base) {
    const r = score / Math.max(1, base);
    const i = STAR_RATIOS.filter((x) => r >= x).length;
    if (i >= STAR_RATIOS.length) return 0;
    const lo = i ? STAR_RATIOS[i - 1] : 0;
    return Math.min(1, Math.max(0, (r - lo) / (STAR_RATIOS[i] - lo)));
  }

  _bindDOM() {
    // Screens
    this.elTitle = document.getElementById('title-screen');
    this.elMenu = document.getElementById('menu-screen');
    this.elSelect = document.getElementById('select-screen');
    this.elSettings = document.getElementById('settings-screen');
    this.elBackdrop = document.getElementById('menu-backdrop');
    this.elAnalysis = document.getElementById('analysis-screen');
    this.elHud = document.getElementById('hud-screen');
    this.elResults = document.getElementById('results-screen');
    this.elPauseModal = document.getElementById('pause-modal');
    this.elErrorBanner = document.getElementById('lobby-error');

    // Title screen: any key / click starts (keyboard handled in _onKeyDown)
    this.elTitle.addEventListener('click', (e) => {
      if (e.target.closest('a')) return;
      this._advanceFromTitle();
    });

    // Main menu
    this.menuItems = Array.from(document.querySelectorAll('#menu-screen .menu-item'));
    this.menuItems.forEach((btn, idx) => {
      btn.addEventListener('mouseenter', () => this._focusMenuItem(idx, true));
      btn.addEventListener('click', () => this._activateMenuItem(idx));
    });

    // Song select
    this.elWheel = document.getElementById('song-wheel');
    this.elDetail = document.getElementById('song-detail');
    this.elRehearsalToggle = document.getElementById('rehearsal-toggle');
    this.elRehearsalToggle.addEventListener('change', () => {
      this.showRehearsal = this.elRehearsalToggle.checked;
      const cur = this._wheelEntries()[this.wheelIndex];
      this._renderWheel();
      const entries = this._wheelEntries();
      const keep = entries.findIndex((en) => cur && en.key === cur.key);
      this._setWheelIndex(keep >= 0 ? keep : 0, false);
      this.elRehearsalToggle.blur();
    });
    // Scrolling the wheel: the scroll distance adds up and the wheel moves one song per WHEEL_STEP pixels, so small
    // trackpad movements still count and a fast flick doesn't skip a whole page (user, Dec 8: "isn't sensitive enough,
    // but then when it does respond it's TOO sensitive"). A mouse notch (~100px) is one song. Steps are spaced at
    // least 70ms apart and any surplus beyond one more step is dropped, so momentum can't bank a burst.
    const WHEEL_STEP = 70;
    let wheelAcc = 0;
    let wheelLastEvt = 0;
    let wheelLastStep = 0;
    document.getElementById('wheel-viewport').addEventListener(
      'wheel',
      (e) => {
        e.preventDefault();
        const now = performance.now();
        const dy = e.deltaY * (e.deltaMode === 1 ? 33 : e.deltaMode === 2 ? 400 : 1);
        if (now - wheelLastEvt > 250 || Math.sign(dy) !== Math.sign(wheelAcc)) wheelAcc = 0; // (a fresh gesture)
        wheelLastEvt = now;
        wheelAcc += dy;
        if (Math.abs(wheelAcc) < WHEEL_STEP || now - wheelLastStep < 70) return;
        const dir = wheelAcc > 0 ? 1 : -1;
        this._setWheelIndex(this.wheelIndex + dir);
        wheelLastStep = now;
        wheelAcc = dir * Math.min(Math.abs(wheelAcc) - WHEEL_STEP, WHEEL_STEP);
      },
      { passive: false }
    );
    document.querySelectorAll('.diff-btn').forEach((btn) => {
      btn.addEventListener('click', () => this._setDensity(btn.dataset.density));
    });
    document.getElementById('part-switch').addEventListener('click', (e) => {
      const b = e.target.closest('.part-btn');
      if (b) this._setPart(b.dataset.part);
    });

    // Custom Track drop zone
    this.elDropZone = document.getElementById('drop-zone');
    this.elDropTitle = document.getElementById('drop-zone-title');
    this.elDropHint = document.getElementById('drop-zone-hint');
    this.elFileInput = document.getElementById('audio-file-input');
    this.elDropZone.addEventListener('click', () => this.elFileInput.click());
    this.elFileInput.addEventListener('change', (e) => {
      if (e.target.files && e.target.files[0]) this._selectLocalFile(e.target.files[0]);
    });
    window.addEventListener('dragover', (e) => {
      e.preventDefault();
      if (this.screenState === 'select') this.elDropZone.classList.add('drag-active');
    });
    window.addEventListener('dragleave', () => this.elDropZone.classList.remove('drag-active'));
    window.addEventListener('drop', (e) => {
      e.preventDefault();
      this.elDropZone.classList.remove('drag-active');
      if (this.screenState !== 'select') return;
      if (e.dataTransfer && e.dataTransfer.files && e.dataTransfer.files[0]) {
        this._selectLocalFile(e.dataTransfer.files[0]);
        // Jump the wheel to the Custom Track card
        const entries = this._wheelEntries();
        this._setWheelIndex(entries.length - 1);
      }
    });

    // Settings
    this.settingRows = Array.from(document.querySelectorAll('#settings-screen .setting-row'));
    this.settingRows.forEach((row, idx) => {
      row.addEventListener('mouseenter', () => this._focusSetting(idx));
    });
    document.getElementById('btn-settings-back').addEventListener('click', () => this._goBack());

    // Sliders (mirrored between Settings and Pause Modal)
    this._bindSliderPair('hitsound-slider', 'pause-hitsound-slider', (val) => {
      const pct = Number(val);
      this.hitsoundPct = pct;
      this.audio.hitsoundVolume = (pct / 100) * 0.72;
      document.getElementById('hitsound-val').textContent = `${pct}%`;
      document.getElementById('pause-hitsound-val').textContent = `${pct}%`;
      this._savePrefs();
    });

    this._bindSliderPair('speed-slider', 'pause-speed-slider', (val) => {
      const speedVal = Number(val); // 1..10 -> approachTime 1.85s .. 0.86s
      this.speedVal = speedVal;
      this.approachTime = 1.96 - speedVal * 0.11;
      document.getElementById('speed-val').textContent = `${speedVal}x`;
      document.getElementById('pause-speed-val').textContent = `${speedVal}x`;
      this._savePrefs();
    });

    this._bindSliderPair('offset-slider', 'pause-offset-slider', (val) => {
      this._setAudioOffsetMs(Number(val));
    });

    // Tap-to-Sync Calibrator & Live Tendency Auto-Adjust Buttons
    this.elSyncModal = document.getElementById('sync-modal');
    document.getElementById('btn-open-sync').addEventListener('click', () => this.openSyncCalibrator());
    document.getElementById('btn-sync-reset').addEventListener('click', () => this._resetSyncTaps());
    document.getElementById('btn-sync-cancel').addEventListener('click', () => this.closeSyncCalibrator());
    document.getElementById('btn-sync-apply').addEventListener('click', () => {
      this._setAudioOffsetMs(this.syncDetectedMs);
      this.recentHitDeltasMs = [];
      this._updatePauseTendencyUI();
      this.closeSyncCalibrator();
    });

    // Start / HUD / Pause / Results Buttons
    document.getElementById('btn-start-game').addEventListener('click', () => this._playSelected());

    this.pauseItems = [
      document.getElementById('btn-resume'),
      document.getElementById('btn-restart'),
      document.getElementById('btn-pause-lobby'),
      document.getElementById('btn-pause-calibrate'),
    ];
    this.pauseItems.forEach((btn, idx) => btn.addEventListener('mouseenter', () => this._focusPauseItem(idx)));
    document.getElementById('btn-resume').addEventListener('click', () => this.resumeConcert());
    document.getElementById('btn-restart').addEventListener('click', () => {
      this.elPauseModal.classList.add('hidden');
      this._beginChartPlayback();
    });
    document.getElementById('btn-pause-lobby').addEventListener('click', () => this.returnToLobby());
    document.getElementById('btn-pause-calibrate').addEventListener('click', () => this.openSyncCalibrator());

    document.getElementById('btn-replay').addEventListener('click', () => {
      this._uiSound('confirm');
      this._beginChartPlayback();
    });
    document.getElementById('btn-results-lobby').addEventListener('click', () => this.returnToLobby());

    // Interactive Dynamic Elevation Scrubber
    this.elTimelineCanvas = document.getElementById('timeline-canvas');
    this.elTimelineCanvas.addEventListener('click', (e) => this._handleTimelineSeek(e));

    // Global Keyboard Listeners
    window.addEventListener('keydown', (e) => this._onKeyDown(e));
    window.addEventListener('keyup', (e) => this._onKeyUp(e));
  }

  _bindSliderPair(idA, idB, onChange) {
    const a = document.getElementById(idA);
    const b = document.getElementById(idB);
    a.addEventListener('input', () => {
      b.value = a.value;
      onChange(a.value);
    });
    b.addEventListener('input', () => {
      a.value = b.value;
      onChange(b.value);
    });
  }

  async _probeBuiltinSidecars() {
    await Promise.all(
      BUILTIN_REPERTOIRE.map(async (track) => {
        const baseSidecar = track.sidecarUrl || track.url.replace(/\.[^/.]+$/, '.cadenza.json');
        try {
          const resp = await fetch(baseSidecar, { cache: 'no-cache' });
          if (resp.ok) {
            const data = await resp.json();
            if (data && Array.isArray(data.melodyNotes)) {
              this.sidecarCache.set(track.id, data);
            }
          }
        } catch (_err) {
          // Live DSP fallback remains available
        }
      })
    );
    if (this.screenState === 'select') this._renderSelectDetail();
    this._renderWheel();
  }

  async _loadRatings() {
    try {
      const resp = await fetch('./ratings.json?v=cm1', { cache: 'no-cache' });
      if (resp.ok) this.ratings = await resp.json();
    } catch (_err) {
      this.ratings = {};
    }
    this._renderWheel();
    if (this.screenState === 'select') this._renderSelectDetail();
  }

  // ------------------------------------------------------------------
  // Screen state machine
  // ------------------------------------------------------------------

  _setScreen(next) {
    const prev = this.screenState;
    this.screenState = next;
    this.elTitle.classList.toggle('hidden', next !== 'title');
    this.elMenu.classList.toggle('hidden', next !== 'menu');
    this.elSelect.classList.toggle('hidden', next !== 'select');
    this.elSettings.classList.toggle('hidden', next !== 'settings');
    this.elBackdrop.classList.toggle('hidden', !MENU_SCREENS.includes(next) && next !== 'analyzing');
    this.elAnalysis.classList.toggle('hidden', next !== 'analyzing');
    this.elHud.classList.toggle('hidden', next !== 'playing' && next !== 'paused');
    this.elResults.classList.toggle('hidden', next !== 'results');
    this.elPauseModal.classList.toggle('hidden', next !== 'paused');

    if (next === 'menu') this._focusMenuItem(this.menuIndex);
    if (next === 'settings') this._focusSetting(this.settingsIndex);
    if (next === 'paused') this._focusPauseItem(0);
    if (next === 'select') {
      this._renderWheel();
      this._setWheelIndex(this.wheelIndex, false, true);
    } else if (prev === 'select') {
      this._stopPreview();
    }
  }

  _advanceFromTitle() {
    if (this.screenState !== 'title') return;
    this.audio.ensureContext();
    this._uiSound('confirm');
    this._setScreen('menu');
  }

  _goBack() {
    this._uiSound('back');
    if (this.screenState === 'menu') this._setScreen('title');
    else if (this.screenState === 'select' || this.screenState === 'settings') this._setScreen('menu');
  }

  _focusMenuItem(idx, fromMouse = false) {
    const n = this.menuItems.length;
    const next = ((idx % n) + n) % n;
    if (fromMouse && next !== this.menuIndex) this._uiSound('move');
    this.menuIndex = next;
    this.menuItems.forEach((btn, i) => btn.classList.toggle('focused', i === next));
  }

  _activateMenuItem(idx) {
    const action = this.menuItems[idx].dataset.menu;
    this._focusMenuItem(idx);
    this._uiSound('confirm');
    if (action === 'play') this._setScreen('select');
    else if (action === 'settings') this._setScreen('settings');
    else if (action === 'calibrate') this.openSyncCalibrator();
  }

  _focusSetting(idx) {
    const n = this.settingRows.length;
    this.settingsIndex = ((idx % n) + n) % n;
    this.settingRows.forEach((row, i) => row.classList.toggle('focused', i === this.settingsIndex));
  }

  _nudgeSetting(dir) {
    const row = this.settingRows[this.settingsIndex];
    const input = row.querySelector('input[type="range"]');
    const step = Number(input.step || 1) * (row.dataset.setting === 'offset' ? 5 : 1) * (row.dataset.setting === 'hitsound' ? 5 : 1);
    const next = Math.max(Number(input.min), Math.min(Number(input.max), Number(input.value) + dir * step));
    if (next === Number(input.value)) return;
    input.value = String(next);
    input.dispatchEvent(new Event('input'));
    this._uiSound('move');
  }

  _focusPauseItem(idx) {
    const n = this.pauseItems.length;
    this.pauseIndex = ((idx % n) + n) % n;
    this.pauseItems.forEach((btn, i) => btn.classList.toggle('focused', i === this.pauseIndex));
  }

  // ------------------------------------------------------------------
  // Song wheel
  // ------------------------------------------------------------------

  _wheelEntries() {
    const songs = BUILTIN_REPERTOIRE.filter((t) => !t.wip || this.showRehearsal).map((t) => ({
      key: t.id,
      type: 'builtin',
      track: t,
    }));
    songs.push({ key: '__custom__', type: 'custom' });
    return songs;
  }

  // timing windows for the chart being played (Easy's are wider)
  _win() {
    return HIT_WINDOW[this.activeChart && this.activeChart.density === 'fewer' ? 'fewer' : 'more'];
  }

  // (a section chart has its own rating, "<song>:<section>"; the full chart's otherwise)
  _ratingFor(trackId, part = 'full') {
    const r = (part && part !== 'full' && this.ratings[`${trackId}:${part}`]) || this.ratings[trackId];
    return r && r.hard ? r.hard.rating : null;
  }

  _ratingMarkup(rating, withCaption = false) {
    if (rating === null || rating === undefined) return '<span class="rating-caption">Unrated</span>';
    if (rating >= 5) {
      return `${'<span class="rating-note">♬</span>'.repeat(4)}${withCaption ? '<span class="rating-caption">Extra Hard</span>' : ''}`;
    }
    const notes = Array.from({ length: 4 }, (_, i) => `<span class="rating-note${i < rating ? ' on' : ''}">♩</span>`).join('');
    const captions = ['Warm-up', 'Easy-going', 'Moderate', 'Challenging', 'Virtuoso'];
    return `${notes}${withCaption ? `<span class="rating-caption">${captions[rating]}</span>` : ''}`;
  }

  _renderWheel() {
    if (!this.elWheel) return;
    const entries = this._wheelEntries();
    this.elWheel.innerHTML = '';
    entries.forEach((en, idx) => {
      const card = document.createElement('button');
      card.type = 'button';
      card.id = `wheel-card-${en.key}`;
      card.className = 'wheel-card';
      card.setAttribute('role', 'option');
      if (en.type === 'builtin') {
        const t = en.track;
        const rating = this._ratingFor(t.id);
        const best = this.bests[`${t.id}:${this.density}`];
        card.innerHTML = `
          <div class="wheel-card-meta">
            <span class="wheel-card-composer">${t.composer}</span>
            <span class="wheel-card-title">${t.title}</span>
          </div>
          <div class="wheel-card-right">
            <span class="rating-notes${rating >= 5 ? ' extra' : ''}">${this._ratingMarkup(rating)}</span>
            ${t.wip ? '<span class="wip-tag">Rehearsal</span>' : `<span class="wheel-card-rank">${best ? (best.virtuoso ? '<span class="wheel-clef">𝄞</span>' : '') + '★'.repeat(best.stars) : ''}</span>`}
          </div>`;
      } else {
        card.classList.add('custom');
        card.innerHTML = `
          <div class="wheel-card-meta">
            <span class="wheel-card-composer">Your Recording</span>
            <span class="wheel-card-title">${this.customFile ? this.customFile.name : 'Custom Track…'}</span>
          </div>
          <div class="wheel-card-right"><span class="wip-tag">Any Audio</span></div>`;
      }
      card.addEventListener('click', () => {
        if (idx === this.wheelIndex) this._playSelected();
        else this._setWheelIndex(idx);
      });
      this.elWheel.appendChild(card);
    });
    this._layoutWheel();
  }

  _layoutWheel() {
    const cards = this.elWheel ? Array.from(this.elWheel.children) : [];
    cards.forEach((card, idx) => {
      const off = idx - this.wheelIndex;
      card.style.setProperty('--offset', String(off));
      card.style.setProperty('--abs', String(Math.min(3, Math.abs(off))));
      card.classList.toggle('selected', off === 0);
      card.classList.toggle('far', Math.abs(off) > 3);
      card.setAttribute('aria-selected', off === 0 ? 'true' : 'false');
    });
  }

  _setWheelIndex(idx, withSound = true, force = false) {
    const entries = this._wheelEntries();
    const next = Math.max(0, Math.min(entries.length - 1, idx));
    const changed = next !== this.wheelIndex;
    if (!changed && !force) return;
    this.wheelIndex = next;
    if (changed && withSound) this._uiSound('move');
    const en = entries[next];
    if (en.type === 'builtin') {
      this.selectedSource = { type: 'builtin', track: en.track };
    } else if (this.customFile) {
      this.selectedSource = { type: 'file', file: this.customFile };
    } else {
      this.selectedSource = { type: 'none' };
    }
    this._layoutWheel();
    this._renderSelectDetail(changed);
    this._schedulePreview(en.type === 'builtin' ? en.track : null);
  }

  // personal bests: per song, difficulty and part (the full chart keeps its old key)
  _bestKey(id, density, part = 'full') {
    return part && part !== 'full' ? `${id}:${density}:${part}` : `${id}:${density}`;
  }

  _setPart(part) {
    if (!PART_LABELS[part] || part === this.part) return;
    this._uiSound('move');
    this.part = part;
    this._renderSelectDetail();
  }

  _setDensity(density) {
    if (density !== 'fewer' && density !== 'more') return;
    if (density !== this.density) this._uiSound('move');
    this.density = density;
    this._savePrefs();
    this._renderWheel();
    this._renderSelectDetail();
  }

  _renderSelectDetail(animate = false) {
    if (!this.elDetail) return;
    const entries = this._wheelEntries();
    const en = entries[Math.min(this.wheelIndex, entries.length - 1)];
    if (!en) return;
    const isCustom = en.type === 'custom';
    this.elErrorBanner.classList.add('hidden');

    document.querySelectorAll('.diff-btn[data-density]').forEach((btn) => {
      const on = btn.dataset.density === this.density;
      btn.classList.toggle('active', on);
      btn.setAttribute('aria-checked', on ? 'true' : 'false');
    });

    const elRating = document.getElementById('detail-rating');
    const bestPanel = document.getElementById('best-panel');
    if (isCustom) {
      document.getElementById('detail-composer').textContent = 'Custom Track';
      document.getElementById('detail-title').textContent = this.customFile ? this.customFile.name.replace(/\.[^/.]+$/, '') : 'Bring Your Own Recording';
      document.getElementById('detail-ensemble').textContent = 'Charted live in your browser from any audio file';
      document.getElementById('detail-length').textContent = '—';
      elRating.className = 'rating-notes';
      elRating.innerHTML = '<span class="rating-caption">Auto-charted</span>';
      bestPanel.classList.add('hidden');
      this.elDropZone.classList.remove('hidden');
    } else {
      const t = en.track;
      const sc = this.sidecarCache.get(t.id);
      document.getElementById('detail-composer').textContent = t.composer;
      document.getElementById('detail-title').textContent = t.title;
      document.getElementById('detail-ensemble').textContent = t.ensemble;
      document.getElementById('detail-length').textContent = sc ? this._formatTime(sc.duration) : '—';
      // (the Part row: Full, then the song's sections; hidden for songs without any)
      const parts = t.parts || [];
      if (!parts.includes(this.part)) this.part = 'full';
      const rating = this._ratingFor(t.id, this.part);
      elRating.className = `rating-notes${rating >= 5 ? ' extra' : ''}`;
      elRating.innerHTML = this._ratingMarkup(rating);
      bestPanel.classList.remove('hidden');
      this.elDropZone.classList.add('hidden');
      const elPart = document.getElementById('part-switch');
      elPart.classList.toggle('hidden', !parts.length);
      elPart.style.gridTemplateColumns = `repeat(${parts.length + 1}, 1fr)`;
      elPart.innerHTML = ['full', ...parts]
        .map((p) => `<button type="button" class="diff-btn part-btn${p === this.part ? ' active' : ''}" data-part="${p}" role="radio" aria-checked="${p === this.part}">${PART_LABELS[p]}</button>`)
        .join('');

      const best = this.bests[this._bestKey(t.id, this.density, this.part)];
      this._paintStars(document.getElementById('best-stars'), best ? best.stars : 0, Boolean(best && best.virtuoso));
      document.getElementById('best-stars-wrap').classList.toggle('empty', !best);
      bestPanel.classList.toggle('no-record', !best);
      document.getElementById('best-score').textContent = best ? best.score.toLocaleString() : 'No record yet';
      document.getElementById('best-acc').textContent = best ? `${best.pct.toFixed(1)}%` : '';
      document.getElementById('best-fc').classList.toggle('hidden', !(best && best.fc));
    }

    document.getElementById('btn-start-game').disabled = isCustom && !this.customFile;

    if (animate) {
      this.elDetail.classList.remove('swap');
      void this.elDetail.offsetWidth; // restart the swap animation
      this.elDetail.classList.add('swap');
    }
  }

  _selectLocalFile(file) {
    this.customFile = file;
    this.selectedSource = { type: 'file', file };
    this.elErrorBanner.classList.add('hidden');
    this.elDropTitle.textContent = file.name;
    const mb = (file.size / (1024 * 1024)).toFixed(1);
    this.elDropHint.textContent = `Ready (${mb} MB) · Click or drop another file to swap`;
    this._renderWheel();
    this._renderSelectDetail();
  }

  _playSelected() {
    if (this.screenState !== 'select') return;
    if (this.selectedSource.type === 'none') {
      this.elFileInput.click();
      return;
    }
    this._uiSound('confirm');
    this._stopPreview();
    this.startConcert();
  }

  // ------------------------------------------------------------------
  // Looping song preview (Song Select)
  // ------------------------------------------------------------------

  _previewWindowFor(track) {
    if (typeof track.previewStart === 'number') return track.previewStart;
    if (this.previewWindowCache.has(track.id)) return this.previewWindowCache.get(track.id);
    const sc = this.sidecarCache.get(track.id);
    let start = 30;
    if (sc && Array.isArray(sc.macroIntensity) && sc.macroIntensity.length > 0) {
      // Loudest + busiest 15s window: macro intensity (10 Hz) weighted by chart note density
      const hz = sc.macroHz || 10;
      const inten = sc.macroIntensity;
      const dur = sc.duration || inten.length / hz;
      const density = new Float32Array(inten.length);
      for (const n of sc.melodyNotes || []) {
        const i = Math.floor(n[0] * hz);
        if (i >= 0 && i < density.length) density[i] += 1;
      }
      const win = Math.round(PREVIEW_LENGTH * hz);
      // (not the first or last 30s; a piece too short for that falls back to its middle)
      let lo = Math.round(PREVIEW_EDGE * hz);
      let hi = Math.round((dur - PREVIEW_EDGE - PREVIEW_LENGTH) * hz);
      if (hi <= lo) {
        lo = Math.max(0, Math.round(((dur - PREVIEW_LENGTH) / 2) * hz));
        hi = lo + 1;
      }
      let sumI = 0;
      let sumD = 0;
      for (let i = lo; i < lo + win && i < inten.length; i++) {
        sumI += inten[i];
        sumD += density[i];
      }
      let best = -1;
      let bestIdx = lo;
      for (let i = lo; i < hi && i + win < inten.length; i++) {
        const score = sumI / win + 0.06 * (sumD / PREVIEW_LENGTH);
        if (score > best) {
          best = score;
          bestIdx = i;
        }
        sumI += inten[i + win] - inten[i];
        sumD += density[i + win] - density[i];
      }
      start = bestIdx / hz;
      this.previewWindowCache.set(track.id, start); // (only once the sidecar is in: until then, a provisional 30s)
    }
    return start;
  }

  _schedulePreview(track) {
    clearTimeout(this.previewTimer);
    if (!track) {
      this._stopPreview();
      return;
    }
    if (this.previewTrackId === track.id && this.previewEl && (!this.previewEl.paused || this.previewLooping)) return;
    this._fadePreviewTo(0, 220, () => {
      this.previewTimer = setTimeout(() => this._startPreview(track), PREVIEW_LEAD_SILENCE);
    });
  }

  _startPreview(track) {
    if (this.screenState !== 'select') return;
    const start = this._previewWindowFor(track);
    if (!this.previewEl) {
      this.previewEl = new Audio();
      this.previewEl.preload = 'auto';
      this.previewEl.addEventListener('timeupdate', () => this._onPreviewTick());
    }
    const el = this.previewEl;
    this.previewTrackId = track.id;
    this.previewStart = start;
    this.previewLooping = false;
    el.volume = 0;
    // (a file the server can't seek into -- no range requests, e.g. What We Do's .ogg -- plays from 0:00 instead; such
    // tracks are fetched whole once and previewed from that copy, which always seeks)
    if (!this.previewBlobUrls) this.previewBlobUrls = new Map();
    const blob = this.previewBlobUrls.get(track.id);
    const want = blob || new URL(track.url, window.location.href).href;
    if (el.src !== want) el.src = blob || track.url;
    const begin = () => {
      try {
        el.currentTime = start;
      } catch (_err) {
        // Seek before metadata; retried on loadedmetadata
      }
      el.play()
        .then(() => {
          if (this.screenState !== 'select' || this.previewTrackId !== track.id) {
            el.pause();
            return;
          }
          if (!blob && Math.abs(el.currentTime - start) > 3) {
            el.pause();
            fetch(track.url, { cache: 'no-store' })
              .then((r) => r.blob())
              .then((b) => {
                this.previewBlobUrls.set(track.id, URL.createObjectURL(b));
                if (this.screenState === 'select' && this.previewTrackId === track.id) this._startPreview(track);
              })
              .catch(() => {});
            return;
          }
          this._fadePreviewTo(PREVIEW_VOLUME, PREVIEW_FADE_IN);
        })
        .catch(() => {});
    };
    if (el.readyState >= 1) begin();
    else el.addEventListener('loadedmetadata', begin, { once: true });
  }

  _onPreviewTick() {
    const el = this.previewEl;
    if (!el || el.paused || this.previewLooping) return;
    if (el.currentTime >= this.previewStart + PREVIEW_LENGTH - PREVIEW_FADE_OUT / 1000) {
      // fade out over the window's last 2s, then 5s of silence, then fade back in from the top
      this.previewLooping = true;
      const id = this.previewTrackId;
      this._fadePreviewTo(0, PREVIEW_FADE_OUT, () => {
        el.pause();
        el.currentTime = this.previewStart;
        clearTimeout(this.previewTimer);
        this.previewTimer = setTimeout(() => {
          this.previewLooping = false;
          if (this.screenState !== 'select' || this.previewTrackId !== id) return;
          el.play()
            .then(() => this._fadePreviewTo(PREVIEW_VOLUME, PREVIEW_FADE_IN))
            .catch(() => {});
        }, PREVIEW_GAP_SILENCE);
      });
    }
  }

  _fadePreviewTo(target, ms, done) {
    cancelAnimationFrame(this.previewFadeRaf);
    const el = this.previewEl;
    if (!el) {
      if (done) done();
      return;
    }
    const from = el.volume;
    const t0 = performance.now();
    const step = (now) => {
      const k = Math.min(1, (now - t0) / ms);
      el.volume = Math.max(0, Math.min(1, from + (target - from) * k));
      if (k < 1) {
        this.previewFadeRaf = requestAnimationFrame(step);
      } else {
        if (target === 0 && !this.previewLooping) el.pause();
        if (done) done();
      }
    };
    this.previewFadeRaf = requestAnimationFrame(step);
  }

  _stopPreview() {
    clearTimeout(this.previewTimer);
    this.previewTrackId = null;
    this.previewLooping = false;
    if (this.previewEl && !this.previewEl.paused) this._fadePreviewTo(0, 300);
  }

  // ------------------------------------------------------------------
  // Synthesized UI sounds (bell tick / brass "tah!" / low thunk)
  // ------------------------------------------------------------------

  _uiSound(kind) {
    const ctx = this.audio.ensureContext();
    if (!ctx) return;
    const vol = Math.max(0, Math.min(1, (this.hitsoundPct ?? 52) / 100));
    if (vol <= 0.001) return;
    const now = ctx.currentTime + 0.005;
    const out = ctx.createGain();
    out.connect(ctx.destination);

    const tone = (type, freq, t0, dur, peak, freqEnd = null) => {
      const osc = ctx.createOscillator();
      const g = ctx.createGain();
      osc.type = type;
      osc.frequency.setValueAtTime(freq, t0);
      if (freqEnd) osc.frequency.exponentialRampToValueAtTime(freqEnd, t0 + dur);
      g.gain.setValueAtTime(0.0001, t0);
      g.gain.exponentialRampToValueAtTime(peak * vol, t0 + 0.012);
      g.gain.exponentialRampToValueAtTime(0.0001, t0 + dur);
      osc.connect(g);
      g.connect(out);
      osc.start(t0);
      osc.stop(t0 + dur + 0.02);
      return osc;
    };

    if (kind === 'move') {
      // Soft celesta-like bell tick
      tone('sine', 1760, now, 0.16, 0.09);
      tone('sine', 3520, now, 0.08, 0.025);
    } else if (kind === 'confirm') {
      // Brass "tah!": filtered sawtooth fifth with a quick swell
      const lp = ctx.createBiquadFilter();
      lp.type = 'lowpass';
      lp.frequency.setValueAtTime(900, now);
      lp.frequency.exponentialRampToValueAtTime(3200, now + 0.06);
      lp.frequency.exponentialRampToValueAtTime(1100, now + 0.32);
      lp.connect(out);
      out.disconnect();
      const brass = ctx.createGain();
      brass.connect(lp);
      lp.connect(ctx.destination);
      [[523.25, 0.11], [783.99, 0.08]].forEach(([f, pk]) => {
        const osc = ctx.createOscillator();
        const g = ctx.createGain();
        osc.type = 'sawtooth';
        osc.frequency.setValueAtTime(f * 0.985, now);
        osc.frequency.exponentialRampToValueAtTime(f, now + 0.04);
        g.gain.setValueAtTime(0.0001, now);
        g.gain.exponentialRampToValueAtTime(pk * vol, now + 0.03);
        g.gain.exponentialRampToValueAtTime(0.0001, now + 0.38);
        osc.connect(g);
        g.connect(brass);
        osc.start(now);
        osc.stop(now + 0.42);
      });
    } else if (kind === 'back') {
      // Low felt thunk
      tone('triangle', 220, now, 0.18, 0.14, 110);
    } else if (kind === 'star') {
      // A new star: a soft rising glockenspiel pair (a fifth), quiet under the music
      tone('sine', 1318.5, now, 0.22, 0.06);
      tone('sine', 1975.5, now + 0.07, 0.3, 0.055);
      tone('sine', 3951, now + 0.07, 0.12, 0.012);
    }
  }

  async startConcert() {
    this.elErrorBanner.classList.add('hidden');
    this.audio.ensureContext();

    // (the part is in the key: each section chart is its own chart -- user, Dec 11: "When I use song select to switch
    // parts, it doesn't seem to be switching tracks")
    const cacheKey =
      this.selectedSource.type === 'builtin'
        ? `builtin:${this.selectedSource.track.id}:${(this.selectedSource.track.parts || []).includes(this.part) ? this.part : 'full'}`
        : `file:${this.selectedSource.file.name}:${this.selectedSource.file.size}:${this.selectedSource.file.lastModified}`;
    this.activeSongId = this.selectedSource.type === 'builtin' ? this.selectedSource.track.id : null;

    if (this.featureCache.has(cacheKey)) {
      this.activeTrackData = this.featureCache.get(cacheKey);
      this.audio.activateTrackAudio(this.activeTrackData);
      this._beginChartPlayback();
      return;
    }

    this._setScreen('analyzing');
    const progFill = document.getElementById('analysis-progress-fill');
    const statusText = document.getElementById('analysis-status-text');
    const updateProgress = (pct, msg) => {
      progFill.style.width = `${Math.round(pct * 100)}%`;
      statusText.textContent = msg;
    };

    try {
      let arrayBuffer = null;
      let sidecarJson = null;
      let title;
      let composer;
      let isExternalStream = false;
      let streamUrl = null;

      this._barSidecar = null;
      if (this.selectedSource.type === 'builtin') {
        const t = this.selectedSource.track;
        title = t.title;
        composer = t.composer;
        updateProgress(0.03, `Loading ${t.title}...`);
        // (a section chart has its own sidecar beside the full one: <song>.<part>.cadenza.json)
        const part = (t.parts || []).includes(this.part) ? this.part : 'full';
        const cacheKey = part === 'full' ? t.id : `${t.id}:${part}`;
        sidecarJson = this.sidecarCache.get(cacheKey) || null;
        let baseSidecar = t.sidecarUrl || t.url.replace(/\.[^/.]+$/, '.cadenza.json');
        if (part !== 'full') baseSidecar = baseSidecar.replace(/\.cadenza\.json/, `.${part}.cadenza.json`);
        const sidecarUrl = `${baseSidecar.split('?')[0]}?v=${Date.now()}`;
        if (!sidecarJson) {
          const sidecarResp = await fetch(sidecarUrl, { cache: 'no-store' }).catch(() => null);
          if (sidecarResp && sidecarResp.ok) {
            sidecarJson = await sidecarResp.json().catch(() => null);
            if (sidecarJson) this.sidecarCache.set(cacheKey, sidecarJson);
          }
        }
        // (the bar lines for the Rest count come from the full chart, whose notes fall on nearly every downbeat; a
        // sparse section's own downbeats can be bars apart -- user, Dec 21, Mercury Upper Brass 1:08: "this says
        // 'REST - 2' for like five straight seconds")
        this._barSidecar = null;
        if (part !== 'full') {
          let full = this.sidecarCache.get(t.id) || null;
          if (!full) {
            const fr = await fetch(`${(t.sidecarUrl || t.url.replace(/\.[^/.]+$/, '.cadenza.json')).split('?')[0]}?v=${Date.now()}`, { cache: 'no-store' }).catch(() => null);
            if (fr && fr.ok) full = await fr.json().catch(() => null);
            if (full) this.sidecarCache.set(t.id, full);
          }
          this._barSidecar = full;
        }

        if (/^https?:\/\//i.test(t.url) && sidecarJson) {
          isExternalStream = true;
          streamUrl = t.url;
        } else {
          const resp = await fetch(t.url);
          if (!resp.ok) {
            throw new Error(`Could not load ${t.url} (HTTP ${resp.status}). Drop any local MP3/M4A/WAV file to play!`);
          }
          arrayBuffer = await resp.arrayBuffer();
        }
      } else {
        const f = this.selectedSource.file;
        title = f.name.replace(/\.[^/.]+$/, '');
        composer = 'Custom Audio Selection';
        updateProgress(0.04, `Reading ${f.name}...`);
        // Also check if a pre-analyzed .cadenza.json exists in ./audio/<basename>.cadenza.json
        const localSidecarUrl = `./audio/${encodeURIComponent(title)}.cadenza.json?v=${Date.now()}`;
        const sidecarResp = await fetch(localSidecarUrl, { cache: 'no-store' }).catch(() => null);
        if (sidecarResp && sidecarResp.ok) {
          sidecarJson = await sidecarResp.json().catch(() => null);
        }
        arrayBuffer = await f.arrayBuffer();
      }

      let decodedBuffer = null;
      let mediaEl = null;
      let features;

      if (isExternalStream && streamUrl && sidecarJson) {
        updateProgress(0.45, `Buffering official concert stream (${title})...`);
        mediaEl = await this.audio.loadMediaStream(streamUrl, sidecarJson.duration);
        features = hydrateSidecarFeatures(sidecarJson, null);
      } else {
        updateProgress(0.06, 'Decoding concert waveform...');
        decodedBuffer = await this.audio.decodeAudio(arrayBuffer);
        features = sidecarJson
          ? hydrateSidecarFeatures(sidecarJson, decodedBuffer)
          : await extractTrackFeatures(decodedBuffer, updateProgress);
      }

      const entry = {
        buffer: decodedBuffer,
        mediaEl,
        features,
        title,
        composer,
      };
      this.featureCache.set(cacheKey, entry);
      this.activeTrackData = entry;
      this._beginChartPlayback();
    } catch (err) {
      console.error(err);
      this._setScreen('select');
      this.elErrorBanner.textContent =
        err.message || 'Unable to decode this audio file. Please try an MP3, M4A, WAV, FLAC, or OGG file.';
      this.elErrorBanner.classList.remove('hidden');
    }
  }

  _beginChartPlayback() {
    const { features, title, composer } = this.activeTrackData;
    this.activeDensity = this.density;
    this.activePart = this.activeSongId ? this.part : 'full';
    this.activeChart = buildChart(features, {
      keyMode: this.keyModeId,
      density: this.density,
    });

    this.stats = this._freshStats();
    this.stats.total = this.activeChart.notes.filter((n) => n.lane >= 0).length;
    this.baseScore = this._baseScore(this.activeChart);
    this.lastHitAt = {};
    this._hudLevel = undefined;
    this._hudMult = undefined;
    // (the record to beat: the New Best bubble shows once when the score passes it; none on a first play)
    const prevBest = this.activeSongId ? this.bests[this._bestKey(this.activeSongId, this.activeDensity, this.activePart)] : null;
    this._runBest = prevBest ? prevBest.score : null;
    this._newBestShown = false;
    document.getElementById('hud-new-best').classList.remove('show');
    this.sectionAccuracyBuckets = new Array(48).fill(null).map(() => ({ sum: 0, count: 0 }));
    this.recentHitDeltasMs = [];
    this.scanCursor = 0;
    this.pressedLanes = new Array(this.activeChart.mode.lanes + 2).fill(false); // (+2: ghost S / L keys)

    // Populate HUD headers
    document.getElementById('hud-title').textContent = title;
    this._baseHudSubtitle = `${composer} · ${DIFFICULTY_LABELS[this.density]}`;
    // (the difficulty in soft red / green: Hard / Easy)
    const elSub = document.getElementById('hud-subtitle');
    elSub.textContent = `${composer} · `;
    const elDiff = document.createElement('span');
    elDiff.className = `hud-diff ${this.density === 'more' ? 'hard' : 'easy'}`;
    elDiff.textContent = DIFFICULTY_LABELS[this.density];
    elSub.appendChild(elDiff);
    if (this.activePart && this.activePart !== 'full') elSub.appendChild(document.createTextNode(` · ${PART_LABELS[this.activePart]}`));
    this._restShown = null;
    // (the bar lines, for counting rests in bars: the downbeats among the chart's notes -- user, Dec 18, rests should
    // count measures, not seconds)
    const barSrc = this._barSidecar && this._barSidecar.melodyNotes ? this._barSidecar : features;
    const mel = barSrc.melodyNotes || [];
    const lv = barSrc.beatLevels || [];
    this._downbeats = mel.map((n, i) => (lv[i] === 0 ? n[0] : null)).filter((t) => t !== null).sort((a, b) => a - b)
      .filter((t, i, a) => !i || t - a[i - 1] > 0.3);
    document.getElementById('hud-rest').classList.remove('show');
    document.getElementById('time-total').textContent = this._formatTime(features.duration);

    this._updateHudStats();
    document.getElementById('hud-judgment').classList.remove('show');

    this._setScreen('playing');
    // Start with -1.5s pre-roll so even opening 0:00 hits glide cleanly down the highway!
    this.audio.play(-1.5);
    this._playStartTs = performance.now(); // (the frame that built the chart is long: not a hitch -- see _loop)
  }

  pauseConcert() {
    if (this.screenState !== 'playing') return;
    this.audio.pause();
    this._updatePauseTendencyUI();
    this._setScreen('paused');
  }

  resumeConcert() {
    if (this.screenState !== 'paused') return;
    this._setScreen('playing');
    this.audio.resume();
  }

  returnToLobby() {
    this.audio.stopSource();
    this.audio.isPlaying = false;
    this._uiSound('back');
    this._setScreen('select');
  }

  _handleTimelineSeek(e) {
    if (!this.activeTrackData || !this.activeChart) return;
    if (this.screenState !== 'playing' && this.screenState !== 'paused') return;

    const rect = this.elTimelineCanvas.getBoundingClientRect();
    const frac = Math.max(0, Math.min(1, (e.clientX - rect.left) / rect.width));
    const targetTime = frac * this.activeTrackData.features.duration;

    // Mark notes prior to targetTime + 0.35s as completed (not missed!) so seeking doesn't tank accuracy
    const notes = this.activeChart.notes;
    let newCursor = 0;
    for (let i = 0; i < notes.length; i++) {
      const n = notes[i];
      if (n.time < targetTime + 0.35) {
        n.hit = true;
        n.missed = false;
        n.holding = false;
        n.completed = true;
        newCursor = i + 1;
      } else {
        n.hit = false;
        n.missed = false;
        n.holding = false;
        n.completed = false;
      }
    }
    this.scanCursor = newCursor;
    this.audio.seek(targetTime);
  }

  _onMenuKey(e) {
    const code = e.code;
    const isUp = code === 'ArrowUp' || code === 'KeyF';
    const isDown = code === 'ArrowDown' || code === 'KeyJ';
    const isLeft = code === 'ArrowLeft' || code === 'KeyD';
    const isRight = code === 'ArrowRight' || code === 'KeyK';
    const isConfirm = code === 'Enter' || code === 'Space';
    const isBack = code === 'Escape' || code === 'Backspace';
    if (e.target && e.target.tagName === 'INPUT' && e.target.type !== 'range' && e.target.type !== 'checkbox') return;

    if (this.screenState === 'title') {
      if (e.repeat || e.metaKey || e.ctrlKey || e.altKey || code === 'Tab') return;
      e.preventDefault();
      this._advanceFromTitle();
      return;
    }

    if (this.screenState === 'menu') {
      if (isUp || isDown) {
        e.preventDefault();
        this._focusMenuItem(this.menuIndex + (isUp ? -1 : 1));
        this._uiSound('move');
      } else if (isConfirm && !e.repeat) {
        e.preventDefault();
        this._activateMenuItem(this.menuIndex);
      } else if (isBack && !e.repeat) {
        e.preventDefault();
        this._goBack();
      }
      return;
    }

    if (this.screenState === 'select') {
      if (isUp || isDown) {
        e.preventDefault();
        this._setWheelIndex(this.wheelIndex + (isUp ? -1 : 1));
      } else if ((isLeft || isRight) && !e.repeat) {
        e.preventDefault();
        this._setDensity(isLeft ? 'fewer' : 'more');
      } else if (code === 'Tab' && !e.repeat) {
        e.preventDefault();
        this._setDensity(this.density === 'more' ? 'fewer' : 'more');
      } else if (isConfirm && !e.repeat) {
        e.preventDefault();
        this._playSelected();
      } else if (isBack && !e.repeat) {
        e.preventDefault();
        this._goBack();
      }
      return;
    }

    if (this.screenState === 'settings') {
      if (isUp || isDown) {
        e.preventDefault();
        this._focusSetting(this.settingsIndex + (isUp ? -1 : 1));
        this._uiSound('move');
      } else if (isLeft || isRight) {
        e.preventDefault();
        this._nudgeSetting(isLeft ? -1 : 1);
      } else if (isConfirm && !e.repeat) {
        e.preventDefault();
        this._goBack();
      } else if (isBack && !e.repeat) {
        e.preventDefault();
        this._goBack();
      }
    }
  }

  _onKeyDown(e) {
    // Menu screens (Title / Main Menu / Song Select / Settings) allow held-key auto-repeat for navigation
    if (!this.syncActive && MENU_SCREENS.includes(this.screenState)) {
      this._onMenuKey(e);
      return;
    }
    if (e.repeat) return;

    // Intercept keys when Tap-to-Sync Calibrator Modal is open!
    if (this.syncActive) {
      if (e.code === 'Escape') {
        e.preventDefault();
        this.closeSyncCalibrator();
        return;
      }
      if (e.code === 'Enter' && this.syncDone) {
        e.preventDefault();
        this._setAudioOffsetMs(this.syncDetectedMs);
        this.recentHitDeltasMs = [];
        this._updatePauseTendencyUI();
        this.closeSyncCalibrator();
        return;
      }
      if (['Space', 'KeyF', 'KeyJ', 'KeyD', 'KeyK'].includes(e.code)) {
        e.preventDefault();
        this._recordSyncTap();
      }
      return;
    }

    if (e.code === 'Escape') {
      if (this.screenState === 'playing') {
        e.preventDefault();
        this.pauseConcert();
      } else if (this.screenState === 'paused') {
        e.preventDefault();
        this.resumeConcert();
      } else if (this.screenState === 'results') {
        e.preventDefault();
        this.returnToLobby();
      }
      return;
    }

    // Pause menu & results keyboard navigation
    if (this.screenState === 'paused') {
      if (['ArrowUp', 'KeyF'].includes(e.code)) {
        e.preventDefault();
        this._focusPauseItem(this.pauseIndex - 1);
        this._uiSound('move');
      } else if (['ArrowDown', 'KeyJ'].includes(e.code)) {
        e.preventDefault();
        this._focusPauseItem(this.pauseIndex + 1);
        this._uiSound('move');
      } else if (e.code === 'Enter' || e.code === 'Space') {
        e.preventDefault();
        this._uiSound('confirm');
        this.pauseItems[this.pauseIndex].click();
      }
      return;
    }
    if (this.screenState === 'results') {
      if (e.code === 'Enter' || e.code === 'Space') {
        e.preventDefault();
        document.getElementById('btn-replay').click();
      }
      return;
    }

    if (this.screenState !== 'playing') return;

    const mode = KEY_MODES[this.keyModeId];
    const laneIdx = this._laneForCode(mode, e.code);
    if (laneIdx === -1) return;
    e.preventDefault();

    // (judge the press at the moment the key went down, not when the page got round to it: a frame that hitches holds
    // key events back, and judging them late turned good hits into misses -- user, Dec 11: "it freezes and picks back
    // up ... It's causing me to miss notes because it's dropping inputs")
    const lag = Math.max(0, Math.min(0.25, (performance.now() - e.timeStamp) / 1000)) || 0;
    const judgedTime = this._getJudgedSongTime() - lag;
    const curIntensity = this._getIntensityAt(judgedTime);

    this.pressedLanes[laneIdx] = true;
    this.audio.playHitSound({
      lane: laneIdx === mode.lanes ? 0 : laneIdx > mode.lanes ? mode.lanes - 1 : laneIdx, // ghosts sound like the end keys
      totalLanes: mode.lanes,
      intensity: curIntensity,
    });
    this._judgeInput({ lane: laneIdx, judgedTime });
  }

  /**
   * Lane index for a key: 0..lanes-1 for the normal keys; in modes with ghost keys (4 keys: S and L), the ghost keys
   * are lanes `lanes` (S, far left) and `lanes + 1` (L, far right). -1 if the key isn't a lane key.
   */
  _laneForCode(mode, code) {
    const idx = mode.codes.indexOf(code);
    if (idx >= 0) return idx;
    const g = mode.ghostCodes ? mode.ghostCodes.indexOf(code) : -1;
    return g >= 0 && (this.activeDensity || this.density) === 'more' ? mode.lanes + g : -1;
  }

  _onKeyUp(e) {
    const mode = KEY_MODES[this.keyModeId];
    const laneIdx = this._laneForCode(mode, e.code);
    if (laneIdx >= 0) {
      this.pressedLanes[laneIdx] = false;
      // Forgiving Hold release: stop holding cleanly without a miss penalty
      if (this.screenState === 'playing' && this.activeChart) {
        const notes = this.activeChart.notes;
        for (let i = Math.max(0, this.scanCursor - 25); i < notes.length; i++) {
          const n = notes[i];
          if (n.holding && n.lane === laneIdx) {
            n.holding = false;
            n.completed = true;
          }
          if (n.time > this._getJudgedSongTime() + 1.0) break;
        }
      }
    }
  }

  _judgeInput({ lane, judgedTime }) {
    if (!this.activeChart) return;
    const notes = this.activeChart.notes;
    const win = this._win();

    let bestNote = null;
    let bestAbsDiff = Infinity;
    for (let i = this.scanCursor; i < notes.length; i++) {
      const n = notes[i];
      if (n.hit || n.missed || n.completed) continue;
      const diff = n.time - judgedTime;
      if (diff > win) break;
      if (n.lane !== lane) continue;
      const absDiff = Math.abs(diff);
      if (absDiff <= win && absDiff < bestAbsDiff) {
        bestAbsDiff = absDiff;
        bestNote = n;
      }
    }

    if (!bestNote) {
      // a trill's tapped key while its hold is down: each tap (once the trill opens, up to the target) scores like a
      // note, but only the hold's first press counts toward the streak or the notes hit (user, Dec 8: "trill hits
      // should count for your SCORE, but not for your combo"); any other press on that key during the trill is forgiven
      for (let i = Math.max(0, this.scanCursor - 25); i < notes.length; i++) {
        const n = notes[i];
        if (n.time > judgedTime) break;
        // a roll's keys after its first hit: each tap on either key (up to the target) scores like a trill tap, never
        // breaks or builds the streak (user, Dec 9: a roll is "like a trill, on two notes ... one per hand")
        if (n.roll && n.hit && n.roll.lanes.includes(lane) && judgedTime <= n.roll.end + 0.05) {
          if ((n.rollTaps || 0) < n.roll.target) {
            n.rollTaps = (n.rollTaps || 0) + 1;
            this.stats.score += NOTE_POINTS * this._multiplier();
            this._updateHudStats();
            this.stage.triggerHitEffect({ lane, totalLanes: this.activeChart.mode.lanes, judgment: 'perfect' });
          }
          return;
        }
        if (!n.trill || n.trill.lane !== lane || judgedTime > n.endTime + 0.05) continue;
        if (n.holding && judgedTime >= n.trill.start - 0.03 && (n.trillTaps || 0) < n.trill.target) {
          n.trillTaps = (n.trillTaps || 0) + 1;
          this.stats.score += NOTE_POINTS * this._multiplier();
          this._updateHudStats();
          this.stage.triggerHitEffect({ lane, totalLanes: this.activeChart.mode.lanes, judgment: 'perfect' });
        }
        return;
      }
      // a stray press (nothing on this key within the window) breaks the streak on Hard; Easy forgives it, and so
      // does a key bounce right after a hit on the same key
      const bounced = this.lastHitAt && judgedTime - (this.lastHitAt[lane] ?? -9) < KEY_BOUNCE;
      if (this.activeChart.density !== 'fewer' && !bounced && this.stats.combo > 0) {
        this.stats.combo = 0;
        this._updateHudStats();
      }
      return;
    }

    // signed timing error, for calibration (positive = late)
    const signedErrMs = Math.round((judgedTime - bestNote.time) * 1000);
    this.recentHitDeltasMs.push(signedErrMs);
    if (this.recentHitDeltasMs.length > 32) this.recentHitDeltasMs.shift();

    if (!this.lastHitAt) this.lastHitAt = {};
    this.lastHitAt[lane] = judgedTime;
    bestNote.hit = true;
    if (bestNote.type === 'hold') {
      bestNote.holding = true;
      bestNote.holdScoredTo = Math.max(judgedTime, bestNote.time);
    } else {
      bestNote.completed = true;
    }

    this._recordJudgment('hit', bestNote.time);
    this.stage.triggerHitEffect({ lane, totalLanes: this.activeChart.mode.lanes, judgment: 'perfect' });
  }

  _recordJudgment(judgment, noteTime) {
    const s = this.stats;
    if (judgment === 'miss') {
      s.miss++;
      s.combo = 0;
    } else {
      s.hit++;
      s.score += NOTE_POINTS * this._multiplier();
      s.combo++;
      if (s.combo > s.maxCombo) s.maxCombo = s.combo;
    }

    // per-section hit rate (kept for a future practice-mode breakdown)
    if (this.activeTrackData) {
      const dur = Math.max(1, this.activeTrackData.features.duration);
      const bIdx = Math.min(
        this.sectionAccuracyBuckets.length - 1,
        Math.max(0, Math.floor((noteTime / dur) * this.sectionAccuracyBuckets.length))
      );
      this.sectionAccuracyBuckets[bIdx].sum += judgment === 'miss' ? 0 : 1;
      this.sectionAccuracyBuckets[bIdx].count += 1;
    }

    this._showJudgmentCallout(judgment);
    this._updateHudStats();
  }

  // (no word on a hit, just the key flash and the streak; a miss shows a soft red "Miss")
  _showJudgmentCallout(judgment) {
    const comboEl = document.getElementById('hud-combo');
    comboEl.style.transform = 'scale(1.1)';
    setTimeout(() => {
      comboEl.style.transform = 'scale(1)';
    }, 75);
    if (judgment !== 'miss') return;
    const el = document.getElementById('hud-judgment');
    el.className = 'judgment-text show judgment-miss';
    el.textContent = 'Miss';
    clearTimeout(this.judgmentTimer);
    this.judgmentTimer = setTimeout(() => el.classList.remove('show'), 520);
  }

  _updateHudStats() {
    const s = this.stats;
    document.getElementById('hud-combo').textContent = String(s.combo);
    document.getElementById('hud-score').textContent = Math.round(s.score).toLocaleString();
    const mult = this._multiplier();
    document.getElementById('hud-mult').innerHTML = `<span class="mult-x">×</span>${mult}`;
    // the ring fills toward the next step (full at the top step); it snaps back rather than unwinding
    const fill = mult >= MAX_MULTIPLIER ? 1 : (s.combo % STREAK_STEP) / STREAK_STEP;
    const ring = document.getElementById('hud-mult-ring');
    ring.classList.toggle('snap', fill < (this._ringFill ?? 0));
    ring.classList.toggle('top', mult >= MAX_MULTIPLIER);
    document.getElementById('hud-ring-fill').style.strokeDashoffset = String(1 - fill);
    this._ringFill = fill;
    const { stars, virtuoso } = this._starsFor(s.score, this.baseScore || 1);
    this._paintStars(document.getElementById('hud-stars'), stars, virtuoso, this._starProgress(s.score, this.baseScore || 1));
    // (a new star level pulses the stars with a soft chime; a new multiplier step pulses the multiplier, silently)
    const level = stars + (virtuoso ? 1 : 0);
    if (this._hudLevel !== undefined && level > this._hudLevel && this.screenState === 'playing') {
      this._pulse(document.getElementById('hud-stars-wrap'));
      this._uiSound('star');
    }
    if (this._hudMult !== undefined && mult > this._hudMult && this.screenState === 'playing') {
      this._pulse(document.getElementById('hud-mult'));
    }
    if (this._runBest && !this._newBestShown && s.score > this._runBest && this.screenState === 'playing') {
      this._newBestShown = true;
      this._pulse(document.getElementById('hud-new-best'), 'show');
    }
    this._hudLevel = level;
    this._hudMult = mult;
  }

  _pulse(el, cls = 'pulse') {
    el.classList.remove(cls);
    void el.offsetWidth; // restart the animation
    el.classList.add(cls);
  }

  // (progress, if given, fills the next star part way)
  _paintStars(el, stars, virtuoso, progress = 0) {
    el.querySelectorAll('.hud-star').forEach((st, i) => {
      st.classList.toggle('on', i < stars);
      st.style.setProperty('--fill', i === stars ? `${(progress * 100).toFixed(1)}%` : '0%');
    });
    const wrap = el.closest('.stars-wrap');
    if (wrap) wrap.classList.toggle('virtuoso', virtuoso);
  }

  _getJudgedSongTime() {
    return this.audio.getSongTime() - this.audioOffsetMs / 1000;
  }

  _getIntensityAt(t) {
    if (!this.activeTrackData || t < 0) return 0.25;
    const f = this.activeTrackData.features;
    const idx = Math.min(f.numFrames - 1, Math.max(0, Math.floor(t / f.frameDt)));
    return f.macroIntensity[idx] || 0.25;
  }

  _loop(ts) {
    // (a long frame while playing: log what the audio was doing, so a hitch can be told apart -- the recording stalling
    // to buffer, or the page itself busy)
    if (this.screenState === 'playing' && ts - this._lastFrameTs > 150 && this.audio && ts - (this._playStartTs || 0) > 500) {
      const m = this.audio.mediaEl;
      const info = { at: +this._getJudgedSongTime().toFixed(2), frameMs: Math.round(ts - this._lastFrameTs),
                     audio: m && this.audio.usingMediaElement ? (m.readyState < 3 ? 'buffering' : m.paused ? 'paused' : 'playing') : 'decoded' };
      (window.__cmHitches = window.__cmHitches || []).push(info);
      console.warn('[concert-master] hitch', info);
    }
    const dt = Math.min(0.05, Math.max(0.001, (ts - this._lastFrameTs) / 1000));
    this._lastFrameTs = ts;

    let songTime = 0;
    if (this.screenState === 'playing' && this.activeChart && this.activeTrackData) {
      songTime = this._getJudgedSongTime();
      this._stepGameplay(songTime);
      this._drawTimelineScrubber(songTime);
      document.getElementById('time-current').textContent = this._formatTime(Math.max(0, songTime));

      if (songTime >= this.activeTrackData.features.duration + 0.45) {
        this._finishConcert();
      }
    } else if (this.screenState === 'paused' && this.activeTrackData) {
      songTime = this._getJudgedSongTime();
    }

    const mode = KEY_MODES[this.keyModeId];
    this.stage.render(dt, {
      isPlaying: this.screenState === 'playing',
      songTime,
      approachTime: this.approachTime,
      mode,
      notes: this.screenState === 'playing' || this.screenState === 'paused' ? this.activeChart?.notes || [] : [],
      pressedLanes: this.pressedLanes,
      features: this.activeTrackData?.features || null,
      ghostEnabled: (this.activeDensity || this.density) === 'more',
    });

    requestAnimationFrame((nextTs) => this._loop(nextTs));
  }

  // Rest marker (section charts rest, sometimes for long stretches): during a rest of REST_MIN+ seconds, a quiet "Rest"
  // and a count of bars to the next entry, so the track never looks stalled (user, Dec 8; bars, Dec 18)
  _updateRest(judgedTime) {
    const notes = this.activeChart.notes;
    let next = null;
    let lastEnd = -Infinity;
    for (let i = Math.max(0, this.scanCursor - 4); i < notes.length; i++) {
      const n = notes[i];
      if (n.lane < 0) continue;
      // (a roll is a tap that lasts to its roll's end: no Rest marker over it -- user, Dec 15, Ride Percussion 2:47:
      // "this shows REST over my roll")
      if (n.time <= judgedTime) { lastEnd = Math.max(lastEnd, (n.roll && n.roll.end) || n.endTime || n.time); continue; }
      next = n.time;
      break;
    }
    const el = document.getElementById('hud-rest');
    const left = next === null ? Infinity : next - judgedTime;
    const resting = next !== null && next - Math.max(lastEnd, 0) >= REST_MIN && judgedTime - lastEnd > 0.6 && left > 1.2;
    // (counted in bars where the bar length is known from the downbeats before the rest; else in seconds)
    const db = (this._downbeats || []).filter((t) => t <= judgedTime + 0.05).slice(-7);
    const gaps = db.slice(1).map((t, i) => t - db[i]).filter((g) => g > 0.6 && g < 8);
    gaps.sort((a, b) => a - b);
    const barLen = gaps.length >= 2 ? gaps[gaps.length >> 1] : null;
    const count = barLen ? Math.max(1, Math.ceil(left / barLen - 0.15)) : Math.ceil(left);
    const label = resting ? `Rest · ${count}` : null;
    if (label !== this._restShown) {
      this._restShown = label;
      if (label) el.textContent = label;
      el.classList.toggle('show', Boolean(label));
    }
  }

  _stepGameplay(judgedTime) {
    const notes = this.activeChart.notes;
    const totalLanes = this.activeChart.mode.lanes;
    this._updateRest(judgedTime);

    // Advance scanCursor past fully resolved notes
    while (this.scanCursor < notes.length) {
      const n = notes[this.scanCursor];
      if (n.completed || (n.missed && n.type !== 'hold') || (n.missed && judgedTime > n.endTime)) {
        this.scanCursor++;
      } else {
        break;
      }
    }

    for (let i = this.scanCursor; i < notes.length; i++) {
      const n = notes[i];
      if (n.time > judgedTime + 0.25) break;

      // Holds: points for every second held (times the multiplier), until the end or until the key is let go
      if (n.holding) {
        const to = Math.min(judgedTime, n.endTime);
        if (to > n.holdScoredTo) {
          this.stats.score += HOLD_POINTS_PER_SEC * (to - n.holdScoredTo) * this._multiplier();
          n.holdScoredTo = to;
          this.stage.laneBeams[n.lane] = 0.55;
          this._updateHudStats();
        }
        if (judgedTime >= n.endTime - 0.04) {
          n.holding = false;
          n.completed = true;
          this.stage.triggerHitEffect({ lane: n.lane, totalLanes, judgment: 'perfect' });
        }
        continue;
      }

      // Check unhit notes passing the miss threshold
      if (!n.hit && !n.missed && !n.completed && judgedTime - n.time > this._win()) {
        n.missed = true;
        if (n.type !== 'hold') n.completed = true;
        this._recordJudgment('miss', n.time);
      }
    }
  }

  _drawTimelineScrubber(songTime) {
    const canvas = this.elTimelineCanvas;
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const w = canvas.clientWidth || 320;
    const h = canvas.clientHeight || 28;
    if (canvas.width !== Math.floor(w * dpr) || canvas.height !== Math.floor(h * dpr)) {
      canvas.width = Math.floor(w * dpr);
      canvas.height = Math.floor(h * dpr);
    }
    const ctx = canvas.getContext('2d');
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    ctx.clearRect(0, 0, w, h);

    const prof = this.activeTrackData.features.elevationProfile;
    const dur = Math.max(0.1, this.activeTrackData.features.duration);
    const prog = Math.max(0, Math.min(1, songTime / dur));

    const barCount = prof.length;
    const barW = w / barCount;

    for (let i = 0; i < barCount; i++) {
      const frac = i / barCount;
      const amp = 0.14 + prof[i] * 0.84;
      const bh = amp * (h - 4);
      const x = i * barW;
      const y = h - bh - 2;

      if (frac <= prog) {
        ctx.fillStyle = prof[i] > 0.65 ? 'hsl(42, 90%, 70%)' : 'hsl(198, 62%, 70%)';
      } else {
        ctx.fillStyle = 'hsla(40, 25%, 70%, 0.22)';
      }
      ctx.fillRect(x, y, Math.max(1, barW - 0.6), bh);
    }

    // Playhead needle
    const px = prog * w;
    ctx.fillStyle = 'hsl(45, 100%, 88%)';
    ctx.fillRect(px - 1, 0, 2, h);
  }

  _finishConcert() {
    this.audio.stopSource();
    this.audio.isPlaying = false;

    const s = this.stats;
    const score = Math.round(s.score);
    const { stars, virtuoso } = this._starsFor(score, this.baseScore || 1);
    const pct = s.total > 0 ? (s.hit / s.total) * 100 : 0;
    const isFc = s.total > 0 && s.miss === 0;

    document.getElementById('res-title').textContent = this.activeTrackData.title;
    document.getElementById('res-sub').textContent = this.activeTrackData.composer;
    const elDiff = document.getElementById('res-diff');
    elDiff.textContent = DIFFICULTY_LABELS[this.activeDensity];
    elDiff.className = `hud-diff ${this.activeDensity === 'more' ? 'hard' : 'easy'}`;
    this._paintStars(document.getElementById('res-stars'), stars, virtuoso);
    document.getElementById('res-score').textContent = score.toLocaleString();
    document.getElementById('res-hit').textContent = s.hit.toLocaleString();
    document.getElementById('res-hit-pct').textContent = `${pct.toFixed(1)}%`;
    document.getElementById('res-streak').textContent = s.maxCombo.toLocaleString();
    document.getElementById('res-fc').classList.toggle('hidden', !isFc);
    document.querySelector('.results-card').classList.toggle('no-chip', !isFc);

    // personal bests (per song x difficulty)
    let isNewBest = false;
    if (this.activeSongId && s.total > 0) {
      const key = this._bestKey(this.activeSongId, this.activeDensity, this.activePart);
      const prev = this.bests[key];
      isNewBest = !prev || score > prev.score;
      if (isNewBest) {
        this.bests[key] = { score, stars, virtuoso, pct: Math.max(pct, prev ? prev.pct : 0), fc: isFc || Boolean(prev && prev.fc) };
      } else if (isFc && !prev.fc) {
        prev.fc = true;
      }
      this._saveBests();
    }
    document.getElementById('res-new-best').classList.toggle('hidden', !isNewBest);

    this._setScreen('results');
    const wrap = document.getElementById('res-stars-wrap');
    wrap.classList.remove('draw-in');
    requestAnimationFrame(() => wrap.classList.add('draw-in'));
  }

  _loadSavedPrefs() {
    this.hitsoundPct = 52;
    this.speedVal = 5.5;
    try {
      // Concert Master prefs (falls back to legacy Cadenza prefs so calibrated offsets carry over)
      const raw = localStorage.getItem('concertmaster_prefs_v1') || localStorage.getItem('cadenza_prefs_v1');
      if (!raw) return;
      const p = JSON.parse(raw);
      if (p.density === 'fewer' || p.density === 'more') this.density = p.density;
      if (typeof p.hitsoundPct === 'number') {
        this.hitsoundPct = Math.max(0, Math.min(100, p.hitsoundPct));
        this.audio.hitsoundVolume = (this.hitsoundPct / 100) * 0.72;
      }
      if (typeof p.speedVal === 'number') {
        this.speedVal = Math.max(1, Math.min(10, p.speedVal));
        this.approachTime = 1.96 - this.speedVal * 0.11;
      }
      if (typeof p.audioOffsetMs === 'number') {
        this.audioOffsetMs = Math.max(-200, Math.min(350, Math.round(p.audioOffsetMs)));
      }
    } catch (_err) {
      // Ignore storage access errors
    }
  }

  _savePrefs() {
    try {
      localStorage.setItem(
        'concertmaster_prefs_v1',
        JSON.stringify({
          density: this.density,
          hitsoundPct: this.hitsoundPct,
          speedVal: this.speedVal,
          audioOffsetMs: this.audioOffsetMs,
        })
      );
    } catch (_err) {
      // Ignore storage access errors
    }
  }

  _loadBests() {
    try {
      this.bests = JSON.parse(localStorage.getItem(BESTS_KEY) || '{}') || {};
      // (Virtuoso is Hard only now; drop it from any Easy records set before that)
      for (const [k, b] of Object.entries(this.bests)) if (k.endsWith(':fewer') && b) b.virtuoso = false;
    } catch (_err) {
      this.bests = {};
    }
  }

  _saveBests() {
    try {
      localStorage.setItem(BESTS_KEY, JSON.stringify(this.bests));
    } catch (_err) {
      // Ignore storage access errors
    }
  }

  _applySavedPrefsToInputs() {
    document.getElementById('hitsound-slider').value = String(this.hitsoundPct);
    document.getElementById('pause-hitsound-slider').value = String(this.hitsoundPct);
    document.getElementById('hitsound-val').textContent = `${this.hitsoundPct}%`;
    document.getElementById('pause-hitsound-val').textContent = `${this.hitsoundPct}%`;

    document.getElementById('speed-slider').value = String(this.speedVal);
    document.getElementById('pause-speed-slider').value = String(this.speedVal);
    document.getElementById('speed-val').textContent = `${this.speedVal}x`;
    document.getElementById('pause-speed-val').textContent = `${this.speedVal}x`;

    this._setAudioOffsetMs(this.audioOffsetMs, false);
  }

  _setAudioOffsetMs(ms, persist = true) {
    const clamped = Math.max(-200, Math.min(350, Math.round(ms)));
    this.audioOffsetMs = clamped;
    const label = `${clamped > 0 ? '+' : ''}${clamped}ms`;
    document.getElementById('offset-slider').value = String(clamped);
    document.getElementById('pause-offset-slider').value = String(clamped);
    document.getElementById('offset-val').textContent = label;
    document.getElementById('pause-offset-val').textContent = label;
    if (persist) this._savePrefs();
  }

  openSyncCalibrator() {
    this.audio.ensureContext();
    this.syncActive = true;
    this._resetSyncTaps();
    this.elSyncModal.classList.remove('hidden');
  }

  // steady 80 BPM woodblock, starting 0.35s from now
  _startSyncMetronome() {
    this._stopSyncMetronome();
    const ctx = this.audio.ensureContext();
    this.syncAnchorCtxTime = ctx.currentTime + 0.35;
    this.syncNextBeatIndex = 0;
    const scheduleAhead = () => {
      if (!this.syncActive) return;
      const now = ctx.currentTime;
      while (this.syncAnchorCtxTime + this.syncNextBeatIndex * this.syncBeatPeriod < now + 0.28) {
        const beatTime = this.syncAnchorCtxTime + this.syncNextBeatIndex * this.syncBeatPeriod;
        const isAccent = this.syncNextBeatIndex % 4 === 0;
        this.audio.scheduleCalibrationClick(beatTime, isAccent);
        this.syncNextBeatIndex++;
      }
    };
    scheduleAhead();
    this.syncSchedulerId = setInterval(scheduleAhead, 90);
  }

  _stopSyncMetronome() {
    if (this.syncSchedulerId) {
      clearInterval(this.syncSchedulerId);
      this.syncSchedulerId = null;
    }
  }

  closeSyncCalibrator() {
    this.syncActive = false;
    this._stopSyncMetronome();
    this.elSyncModal.classList.add('hidden');
  }

  // (Reset: empty dots, metronome running again)
  _resetSyncTaps() {
    this.syncTapOffsetsMs = [];
    this.syncDetectedMs = this.audioOffsetMs;
    this.syncDone = false;
    document.querySelectorAll('#sync-dots .sync-dot').forEach((d) => d.classList.remove('filled'));
    const res = document.getElementById('sync-result');
    res.textContent = 'Keep tapping…';
    res.classList.add('pending');
    document.getElementById('btn-sync-apply').disabled = true;
    if (this.syncActive) this._startSyncMetronome();
  }

  _recordSyncTap() {
    if (!this.audio.ctx || this.syncDone) return;
    const tapCtxTime = this.audio.ctx.currentTime;
    const elapsed = tapCtxTime - this.syncAnchorCtxTime;
    if (elapsed < -0.25) return;

    // Asymmetric wrap into [-220ms, +530ms] across the 750ms beat period so even +350ms Bluetooth
    // headphone latency never wraps negatively!
    const period = this.syncBeatPeriod;
    let beatIdx = Math.floor((elapsed + 0.22) / period);
    if (beatIdx < 0) beatIdx = 0;
    const targetBeatTime = this.syncAnchorCtxTime + beatIdx * period;
    const deltaMs = Math.round((tapCtxTime - targetBeatTime) * 1000);
    if (deltaMs < -200 || deltaMs > 480) return;

    const clampedDelta = Math.max(-200, Math.min(350, deltaMs));
    this.syncTapOffsetsMs.push(clampedDelta);

    // Drop tap #1 once >=2 taps exist (first tap is usually rhythm lock-in), then compute trimmed median
    const usable =
      this.syncTapOffsetsMs.length >= 2 ? this.syncTapOffsetsMs.slice(1) : this.syncTapOffsetsMs.slice();
    usable.sort((a, b) => a - b);
    let trimmed = usable;
    if (usable.length >= 6) {
      trimmed = usable.slice(1, usable.length - 1);
    }
    const mid = Math.floor(trimmed.length / 2);
    const medianMs =
      trimmed.length % 2 === 1 ? trimmed[mid] : Math.round((trimmed[mid - 1] + trimmed[mid]) * 0.5);
    this.syncDetectedMs = medianMs;

    // a dot per tap; on the eighth the offset (from all the taps, above) shows under the dots and the metronome stops
    const count = this.syncTapOffsetsMs.length;
    document.querySelectorAll('#sync-dots .sync-dot').forEach((d, i) => d.classList.toggle('filled', i < count));
    if (count >= 8) {
      this.syncDone = true;
      this._stopSyncMetronome();
      const res = document.getElementById('sync-result');
      res.textContent = `${medianMs > 0 ? '+' : ''}${medianMs} ms`;
      res.classList.remove('pending');
      document.getElementById('btn-sync-apply').disabled = false;
    }
  }

  _computeMedianHitDeltaMs() {
    if (this.recentHitDeltasMs.length < 5) return null;
    const sorted = this.recentHitDeltasMs.slice().sort((a, b) => a - b);
    const mid = Math.floor(sorted.length / 2);
    return sorted.length % 2 === 1 ? sorted[mid] : Math.round((sorted[mid - 1] + sorted[mid]) * 0.5);
  }

  // (the pause screen's "recent hits" row was removed, Dec 7: "remove recent hits: ... bar entirely")
  _updatePauseTendencyUI() {}

  _formatTime(sec) {
    const total = Math.max(0, Math.floor(sec));
    const m = Math.floor(total / 60);
    const s = total % 60;
    return `${m}:${String(s).padStart(2, '0')}`;
  }
}

window.addEventListener('DOMContentLoaded', () => {
  // (exposed for sandbox/screens.html, which drives the real UI into each screen with frozen example data)
  window.__cmApp = new ConcertMasterApp();
});
