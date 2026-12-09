(() => {
  'use strict';

  const DEX = window.DEX || [];
  const CDN = 'https://tcgplayer-cdn.tcgplayer.com/product/';
  const thumbUrl = id => `${CDN}${id}_200w.jpg`;
  const fullUrl = id => `${CDN}${id}_in_1000x1000.jpg`;
  const money = new Intl.NumberFormat('en-US', { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  const reduceMotion = matchMedia('(prefers-reduced-motion: reduce)').matches;

  const $ = id => document.getElementById(id);
  const binder = $('binder');
  const viewer = $('viewer');
  const card = $('card');
  const cardImg = $('card-img');
  const nameEl = $('viewer-name');
  const priceEl = $('viewer-price');
  const strip = $('strip');
  const prevBtn = $('viewer-prev');
  const nextBtn = $('viewer-next');
  const closeBtn = $('viewer-close');

  /* ───────── Settings state ───────── */
  const STORE = 'illustration-dex:settings';
  const settings = Object.assign({ lang: 'jp', sort: 'price', prices: false, sa: false, fa: false, te: false, tt: false, vm: false, sh: false, unpriced: true }, (() => {
    try {
      const s = JSON.parse(localStorage.getItem(STORE)) || {};
      if ('sr' in s) { s.sa = s.fa = s.sr; delete s.sr; }   // old single "Super Rares" switch
      return s;
    } catch { return {}; }
  })());

  // which of a Pokémon's cards are in play under the current settings
  //   base: always · sa: special-art Super Rares · fa: plain full arts · vm: VMAX/VSTAR
  //   tt: Tag Team special arts · ttfa: Tag Team plain full arts (needs Tag Teams AND Full Arts)
  //   cards with no market price (p == null) only when "Cards without prices" is on
  // sorted by price (cheapest first, unpriced last) or release date (oldest first, then price)
  const byPrice = (a, b) => (a.p == null) - (b.p == null) || (a.p || 0) - (b.p || 0);
  const byDate = (a, b) => (a.d || 0) - (b.d || 0) || byPrice(a, b);
  const visibleCards = mon => (mon.cards[settings.lang] || []).filter(c =>
    (c.p != null || settings.unpriced) &&
    (!c.k || (
      c.k === 'ttfa' ? settings.tt && settings.fa :
      c.k === 'te' ? settings.te || settings.fa :          // Tera full arts: own switch, or with all full arts
      settings[c.k])))
    .sort(settings.sort === 'date' ? byDate : byPrice);

  let current = null;   // dex entry
  let slides = [];      // its visible cards
  let index = 0;        // slide index
  let opener = null;    // element to refocus on close
  let token = 0;        // guards against stale image loads

  /* ───────── Binder ───────── */
  const pockets = [];

  function buildBinder() {
    const frag = document.createDocumentFragment();
    for (let p = 0; p < DEX.length; p += 9) {
      const sheet = document.createElement('section');
      sheet.className = 'sheet';
      sheet.style.setProperty('--i', p / 9);
      sheet.setAttribute('aria-label', `Page ${p / 9 + 1}`);

      DEX.slice(p, p + 9).forEach(mon => {
        const btn = document.createElement('button');
        btn.type = 'button';
        btn.className = 'pocket';
        btn.id = `mon-${mon.n}`;
        btn.dataset.n = mon.n;

        const art = document.createElement('img');
        art.className = 'pocket__art';
        art.src = `art/${mon.n}.webp`;
        art.alt = '';
        art.loading = 'lazy';
        art.decoding = 'async';
        art.draggable = false;
        art.addEventListener('load', () => art.classList.add('is-ready'), { once: true });

        const name = document.createElement('span');
        name.className = 'pocket__name';
        name.textContent = mon.name;

        const pips = document.createElement('span');
        pips.className = 'pocket__pips';
        pips.setAttribute('aria-hidden', 'true');

        btn.append(art, name, pips);
        frag.appendChild(sheet).appendChild(btn);
        pockets.push({ mon, btn, pips });
      });
    }
    binder.appendChild(frag);
    refreshPockets();
  }

  function refreshPockets() {
    pockets.forEach(({ mon, btn, pips }) => {
      const count = visibleCards(mon).length;
      const has = count > 0;
      btn.classList.toggle('has-cards', has);
      btn.setAttribute('aria-label', has ? `${mon.name}, ${count} card${count > 1 ? 's' : ''}` : mon.name);
      if (has) btn.removeAttribute('aria-disabled'); else btn.setAttribute('aria-disabled', 'true');
      pips.textContent = '';
      for (let k = 0; k < Math.min(count, 7); k++) pips.appendChild(document.createElement('i'));
    });
  }

  binder.addEventListener('click', e => {
    const btn = e.target.closest('.pocket.has-cards');
    if (!btn) return;
    open(Number(btn.dataset.n), btn);
  });

  /* ───────── Viewer ───────── */
  function open(n, from) {
    const mon = DEX[n - 1];
    if (!mon || !visibleCards(mon).length) return;
    current = mon;
    slides = visibleCards(mon);
    index = 0;
    opener = from || document.activeElement;

    nameEl.textContent = mon.name;
    if (mon.c) {
      viewer.style.setProperty('--c1', mon.c[0]);
      viewer.style.setProperty('--c2', mon.c[1] || mon.c[0]);
    }
    buildStrip();
    viewer.hidden = false;
    document.body.classList.add('is-locked');
    requestAnimationFrame(() => viewer.classList.add('is-open'));
    show(0, 'pop');
    viewer.focus({ preventScroll: true });
    if (location.hash !== `#${n}`) history.replaceState(null, '', `#${n}`);
  }

  function close() {
    if (viewer.hidden) return;
    viewer.classList.remove('is-open');
    document.body.classList.remove('is-locked');
    history.replaceState(null, '', location.pathname + location.search);
    setTimeout(() => {
      viewer.hidden = true;
      cardImg.removeAttribute('src');
    }, reduceMotion ? 0 : 420);
    if (opener) opener.focus({ preventScroll: true });
    current = null;
  }

  function buildStrip() {
    strip.textContent = '';
    strip.dataset.count = slides.length;
    viewer.classList.toggle('is-single', slides.length === 1);
    slides.forEach((c, i) => {
      const t = document.createElement('button');
      t.type = 'button';
      t.className = 'thumb';
      t.id = `thumb-${i}`;
      t.setAttribute('aria-label', `Card ${i + 1} of ${slides.length}`);
      const img = document.createElement('img');
      img.src = thumbUrl(c.id);
      img.alt = '';
      img.loading = 'lazy';
      img.decoding = 'async';
      t.appendChild(img);
      t.addEventListener('click', () => go(i));
      strip.appendChild(t);
    });
  }

  function go(i) {
    if (!current) return;
    const n = slides.length;
    const next = (i + n) % n;
    if (next === index) return;
    show(next, i > index ? 'next' : 'prev');
  }

  function renderPrice(c) {
    priceEl.innerHTML = c.p == null ? '—' : `<span class="cur">$</span>${money.format(c.p)}`;
  }

  function show(i, mode) {
    const c = slides[i];
    index = i;
    const my = ++token;

    renderPrice(c);

    // nav state
    const many = slides.length > 1;
    prevBtn.disabled = !many;
    nextBtn.disabled = !many;
    [...strip.children].forEach((t, k) => t.setAttribute('aria-current', k === i ? 'true' : 'false'));
    const active = strip.children[i];
    if (active) {
      // scroll only the strip; scrollIntoView would also nudge the viewer itself
      const left = active.offsetLeft - (strip.clientWidth - active.offsetWidth) / 2;
      strip.scrollTo({ left: Math.max(0, left), behavior: reduceMotion ? 'auto' : 'smooth' });
    }

    const swap = () => {
      if (my !== token) return;
      card.classList.remove('is-loaded', 'slide-out-left', 'slide-out-right');
      cardImg.alt = `${current.name} card ${i + 1}`;

      const src = fullUrl(c.id);
      const img = new Image();
      img.decoding = 'async';
      img.onload = () => {
        if (my !== token) return;
        cardImg.src = src;
        card.classList.add('is-loaded');
      };
      img.onerror = () => {
        if (my !== token) return;
        cardImg.src = thumbUrl(c.id);  // fall back to the small image
        card.classList.add('is-loaded');
      };
      img.src = src;

      animate(mode === 'pop' ? 'pop-in' : mode === 'next' ? 'slide-in-left' : 'slide-in-right');
      preload(i);
    };

    if (mode === 'pop' || reduceMotion) swap();
    else {
      animate(mode === 'next' ? 'slide-out-left' : 'slide-out-right');
      setTimeout(swap, 230);
    }
  }

  function animate(cls) {
    card.classList.remove('slide-in-left', 'slide-in-right', 'pop-in', 'slide-out-left', 'slide-out-right');
    void card.offsetWidth; // restart animation
    card.classList.add(cls);
  }

  function preload(i) {
    const n = slides.length;
    [i + 1, i - 1].forEach(k => {
      const c = slides[(k + n) % n];
      if (c) { const im = new Image(); im.src = fullUrl(c.id); }
    });
  }

  prevBtn.addEventListener('click', () => go(index - 1));
  nextBtn.addEventListener('click', () => go(index + 1));
  closeBtn.addEventListener('click', close);

  // click on empty backdrop closes
  viewer.addEventListener('click', e => {
    if (e.target === viewer || e.target.classList.contains('viewer__stage')) close();
  });

  document.addEventListener('keydown', e => {
    if (viewer.hidden) return;
    if (e.key === 'Escape') { e.preventDefault(); close(); }
    else if (e.key === 'ArrowRight') { e.preventDefault(); go(index + 1); }
    else if (e.key === 'ArrowLeft') { e.preventDefault(); go(index - 1); }
    else if (e.key === 'Tab') trapFocus(e);
  });

  function trapFocus(e) {
    const f = [...viewer.querySelectorAll('button:not([disabled])')].filter(b => b.offsetParent !== null);
    if (!f.length) return;
    const first = f[0], last = f[f.length - 1];
    if (e.shiftKey && document.activeElement === first) { e.preventDefault(); last.focus(); }
    else if (!e.shiftKey && document.activeElement === last) { e.preventDefault(); first.focus(); }
  }

  /* ───────── Tilt + glare ───────── */
  if (!reduceMotion) {
    const stage = card.parentElement;
    let raf = 0;
    stage.addEventListener('pointermove', e => {
      if (e.pointerType === 'touch') return;
      const r = card.getBoundingClientRect();
      const x = (e.clientX - r.left) / r.width;
      const y = (e.clientY - r.top) / r.height;
      if (x < -0.25 || x > 1.25 || y < -0.15 || y > 1.15) return reset();
      cancelAnimationFrame(raf);
      raf = requestAnimationFrame(() => {
        const cx = Math.min(Math.max(x, 0), 1), cy = Math.min(Math.max(y, 0), 1);
        card.classList.add('is-tracking');
        card.style.setProperty('--ry', `${(cx - 0.5) * 16}deg`);
        card.style.setProperty('--rx', `${(0.5 - cy) * 16}deg`);
        card.style.setProperty('--gx', `${cx * 100}%`);
        card.style.setProperty('--gy', `${cy * 100}%`);
        card.style.setProperty('--glare', '1');
      });
    });
    stage.addEventListener('pointerleave', reset);
    function reset() {
      cancelAnimationFrame(raf);
      card.classList.remove('is-tracking');
      card.style.setProperty('--rx', '0deg');
      card.style.setProperty('--ry', '0deg');
      card.style.setProperty('--glare', '0');
    }
  }

  /* ───────── Swipe ───────── */
  (() => {
    const stage = card.parentElement;
    let x0 = null, y0 = null, t0 = 0;
    stage.addEventListener('touchstart', e => {
      const t = e.touches[0];
      x0 = t.clientX; y0 = t.clientY; t0 = Date.now();
    }, { passive: true });
    stage.addEventListener('touchend', e => {
      if (x0 === null) return;
      const t = e.changedTouches[0];
      const dx = t.clientX - x0, dy = t.clientY - y0;
      if (Math.abs(dx) > 40 && Math.abs(dx) > Math.abs(dy) * 1.3 && Date.now() - t0 < 700) {
        go(index + (dx < 0 ? 1 : -1));
      }
      x0 = y0 = null;
    }, { passive: true });
  })();

  /* ───────── Settings panel ───────── */
  const settingsBtn = $('settings-btn');
  const settingsPanel = $('settings-panel');
  const switches = { prices: $('opt-prices'), sa: $('opt-sa'), fa: $('opt-fa'), te: $('opt-te'), tt: $('opt-tt'), vm: $('opt-vm'), sh: $('opt-sh'), unpriced: $('opt-unpriced') };
  const segs = [...settingsPanel.querySelectorAll('.seg')];   // language + sort pills
  segs.forEach(seg => {
    const key = seg.dataset.setting;
    const opts = [...seg.querySelectorAll('.seg__opt')];
    opts.forEach(b => b.addEventListener('click', () => {
      if (settings[key] === b.dataset.value) return;
      settings[key] = b.dataset.value;
      applySettings();
      saveSettings();
      refreshPockets();
    }));
    seg.addEventListener('keydown', e => {
      if (e.key !== 'ArrowLeft' && e.key !== 'ArrowRight') return;
      e.preventDefault();
      const other = opts.find(b => b.dataset.value !== settings[key]);
      other.click(); other.focus();
    });
  });

  function applySettings() {
    Object.entries(switches).forEach(([key, el]) => { el.checked = !!settings[key]; });
    document.body.classList.toggle('show-prices', !!settings.prices);
    segs.forEach(seg => {
      const opts = [...seg.querySelectorAll('.seg__opt')];
      const val = settings[seg.dataset.setting];
      seg.dataset.pos = String(Math.max(0, opts.findIndex(b => b.dataset.value === val)));
      opts.forEach(b => b.setAttribute('aria-checked', String(b.dataset.value === val)));
    });
  }

  function saveSettings() {
    try { localStorage.setItem(STORE, JSON.stringify(settings)); } catch { /* private mode */ }
  }

  function toggleSettings(open) {
    const show = open ?? settingsPanel.hidden;
    settingsPanel.hidden = !show;
    settingsBtn.setAttribute('aria-expanded', String(show));
  }

  settingsBtn.addEventListener('click', e => { e.stopPropagation(); toggleSettings(); });
  Object.entries(switches).forEach(([key, el]) => {
    el.addEventListener('change', () => {
      settings[key] = el.checked;
      applySettings();
      saveSettings();
      if (key !== 'prices') refreshPockets();
    });
  });
  document.addEventListener('click', e => {
    if (!settingsPanel.hidden && !e.target.closest('.settings')) toggleSettings(false);
  });
  document.addEventListener('keydown', e => {
    if (e.key === 'Escape' && !settingsPanel.hidden && viewer.hidden) { toggleSettings(false); settingsBtn.focus(); }
  });

  /* ───────── Boot ───────── */
  applySettings();
  buildBinder();

  const fromHash = () => {
    const n = parseInt(location.hash.slice(1), 10);
    if (n >= 1 && n <= DEX.length) open(n, $(`mon-${n}`));
  };
  fromHash();
  window.addEventListener('hashchange', () => { if (viewer.hidden) fromHash(); });
})();
