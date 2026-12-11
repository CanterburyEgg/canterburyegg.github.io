(() => {
  'use strict';

  const DEX = window.DEX || [];
  const CDN = 'https://tcgplayer-cdn.tcgplayer.com/product/';
  // Chinese exclusives aren't on TCGplayer: ids are "cn<PriceCharting id>" with one local image,
  // and they show under both JP and EN since no other print exists
  const isLocal = id => typeof id === 'string' && id.startsWith('cn');
  const thumbUrl = id => isLocal(id) ? `art/cn/${id.slice(2)}.jpg` : `${CDN}${id}_200w.jpg`;
  const fullUrl = id => isLocal(id) ? `art/cn/${id.slice(2)}.jpg` : `${CDN}${id}_in_1000x1000.jpg`;
  Object.entries((window.CN && window.CN.dex) || {}).forEach(([n, list]) => {
    const mon = DEX[Number(n) - 1];
    if (!mon) return;
    ['jp', 'en'].forEach(lang => { mon.cards[lang] = [...(mon.cards[lang] || []), ...list]; });
  });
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

  /* ───────── Collection state ─────────
     { [dex number]: { id: chosen card's product id, owned: bool } }, saved in localStorage */
  const COL_STORE = 'illustration-dex:collection';
  const collection = (() => {
    try { return JSON.parse(localStorage.getItem(COL_STORE)) || {}; } catch { return {}; }
  })();
  const saveCollection = () => {
    try { localStorage.setItem(COL_STORE, JSON.stringify(collection)); } catch { /* private mode */ }
  };
  const cardById = new Map();
  DEX.forEach(mon => Object.values(mon.cards).forEach(list => list.forEach(c => cardById.set(c.id, c))));

  // the slideshow for a Pokémon: what the settings allow, plus its chosen card even if filtered out
  function slidesFor(mon) {
    const list = visibleCards(mon);
    const pick = collection[mon.n];
    if (pick && cardById.has(pick.id) && !list.some(c => c.id === pick.id)) list.unshift(cardById.get(pick.id));
    return list;
  }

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

        const chosen = document.createElement('img');      // the collected card, when one is chosen
        chosen.className = 'pocket__card';
        chosen.alt = '';
        chosen.decoding = 'async';
        chosen.draggable = false;

        btn.append(art, name, pips, chosen);

        // acquired toggle, a sibling of the pocket (buttons can't nest), shown on chosen cards
        const check = document.createElement('button');
        check.type = 'button';
        check.className = 'slot__check';
        check.dataset.n = mon.n;
        check.innerHTML = '<svg viewBox="0 0 24 24" aria-hidden="true"><path d="M6 12.5l4 4 8-9"/></svg>';

        const slot = document.createElement('div');
        slot.className = 'slot';
        slot.append(btn, check);
        frag.appendChild(sheet).appendChild(slot);
        pockets.push({ mon, btn, pips, chosen, slot, check });
      });
    }
    binder.appendChild(frag);
    refreshPockets();
  }

  function refreshPockets() {
    pockets.forEach(p => refreshPocket(p));
    updateTally();
  }

  function refreshPocket({ mon, btn, pips, chosen, slot, check }) {
    const count = slidesFor(mon).length;
    const has = count > 0;
    const pick = collection[mon.n];
    const picked = !!(pick && cardById.has(pick.id));
    const owned = picked && !!pick.owned;
    btn.classList.toggle('has-cards', has);
    btn.classList.toggle('is-picked', picked);
    btn.classList.toggle('is-owned', owned);
    slot.classList.toggle('is-picked', picked);
    slot.classList.toggle('is-owned', owned);
    check.tabIndex = picked ? 0 : -1;
    check.setAttribute('aria-pressed', String(owned));
    check.setAttribute('aria-label', `${mon.name}: ${owned ? 'acquired' : 'mark as acquired'}`);
    if (picked) {
      const src = thumbUrl(pick.id);
      if (chosen.getAttribute('src') !== src) chosen.src = src;
    }
    btn.setAttribute('aria-label',
      picked ? `${mon.name}, collecting${pick.owned ? ', acquired' : ''}` :
      has ? `${mon.name}, ${count} card${count > 1 ? 's' : ''}` : mon.name);
    if (has) btn.removeAttribute('aria-disabled'); else btn.setAttribute('aria-disabled', 'true');
    pips.textContent = '';
    for (let k = 0; k < Math.min(count, 7); k++) pips.appendChild(document.createElement('i'));
  }

  /* ───────── Tally: prices of chosen cards ───────── */
  const tally = $('tally');
  function fmtMoney(v) { return `<span class="cur">$</span>${money.format(v)}`; }
  function updateTally() {
    let total = 0, owned = 0, nOwned = 0, nAll = 0, unpriced = 0;
    Object.values(collection).forEach(pick => {
      const c = cardById.get(pick.id);
      if (!c) return;
      nAll++;
      if (pick.owned) nOwned++;
      if (c.p == null) { unpriced++; return; }
      total += c.p;
      if (pick.owned) owned += c.p;
    });
    tally.hidden = nAll === 0;
    if (!nAll) return;
    $('tally-total').innerHTML = `${fmtMoney(total)}<small>${nAll} card${nAll > 1 ? 's' : ''}${unpriced ? ` · ${unpriced} unpriced` : ''}</small>`;
    $('tally-owned').innerHTML = `${fmtMoney(owned)}<small>${nOwned}</small>`;
    $('tally-togo').innerHTML = `${fmtMoney(total - owned)}<small>${nAll - nOwned}</small>`;
  }

  binder.addEventListener('click', e => {
    const check = e.target.closest('.slot__check');
    if (check) {                                              // toggle acquired right from the binder
      const n = Number(check.dataset.n);
      const pick = collection[n];
      if (!pick) return;
      pick.owned = !pick.owned;
      saveCollection();
      const p = pockets.find(p => p.mon.n === n);
      if (p) refreshPocket(p);
      updateTally();
      if (!reduceMotion) { check.classList.remove('is-bump'); void check.offsetWidth; check.classList.add('is-bump'); }
      return;
    }
    const btn = e.target.closest('.pocket.has-cards');
    if (!btn) return;
    open(Number(btn.dataset.n), btn);
  });

  /* ───────── Viewer ───────── */
  function open(n, from) {
    const mon = DEX[n - 1];
    if (!mon || !slidesFor(mon).length) return;
    current = mon;
    slides = slidesFor(mon);
    const pick = collection[mon.n];
    index = pick ? Math.max(0, slides.findIndex(c => c.id === pick.id)) : 0;   // reopen on the chosen card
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
    show(index, 'pop');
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
    priceEl.innerHTML = (c.p == null ? '—' : `<span class="cur">$</span>${money.format(c.p)}`) + (c.cn ? ' <span class="viewer__tag">Chinese exclusive</span>' : '');
  }

  /* ───────── Collect action (bookmark on the card's corner) ───────── */
  const collectBtn = $('btn-collect');

  function updateActions() {
    if (!current) return;
    const c = slides[index];
    const pick = collection[current.n];
    const isChosen = !!(pick && c && pick.id === c.id);
    collectBtn.setAttribute('aria-pressed', String(isChosen));
    collectBtn.setAttribute('aria-label', isChosen ? 'Stop collecting this card' : 'Collect this card');
    [...strip.children].forEach((t, k) => t.classList.toggle('is-chosen', !!pick && slides[k] && slides[k].id === pick.id));
  }

  function afterCollectionChange(btn) {
    saveCollection();
    const p = pockets.find(p => p.mon === current);
    if (p) refreshPocket(p);
    updateTally();
    updateActions();
    if (btn && !reduceMotion) { btn.classList.remove('is-bump'); void btn.offsetWidth; btn.classList.add('is-bump'); }
  }

  collectBtn.addEventListener('click', () => {
    if (!current) return;
    const c = slides[index];
    const pick = collection[current.n];
    if (pick && pick.id === c.id) delete collection[current.n];                 // un-choose
    else collection[current.n] = { id: c.id, owned: false };                   // choose (or switch to) this art
    afterCollectionChange(collectBtn);
  });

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
    updateActions();
    const active = strip.children[i];
    if (active) {
      // scroll only the strip; scrollIntoView would also nudge the viewer itself
      const left = active.offsetLeft - (strip.clientWidth - active.offsetWidth) / 2;
      strip.scrollTo({ left: Math.max(0, left), behavior: reduceMotion ? 'auto' : 'smooth' });
    }

    const swap = () => {
      if (my !== token) return;
      card.classList.remove('is-loaded', 'is-preview', 'slide-out-left', 'slide-out-right');
      cardImg.alt = `${current.name} card ${i + 1}`;

      // show the small thumbnail right away (usually already cached), softly blurred,
      // then sharpen to the full-size image when it arrives
      const src = fullUrl(c.id);
      let full = false;
      const thumb = new Image();
      thumb.onload = () => {
        if (my !== token || full) return;
        cardImg.src = thumb.src;
        card.classList.add('is-loaded', 'is-preview');
      };
      thumb.src = thumbUrl(c.id);

      const img = new Image();
      img.decoding = 'async';
      img.onload = () => {
        if (my !== token) return;
        full = true;
        cardImg.src = src;
        card.classList.add('is-loaded');
        card.classList.remove('is-preview');
      };
      img.onerror = () => {
        if (my !== token) return;
        full = true;
        cardImg.src = thumbUrl(c.id);  // fall back to the small image
        card.classList.add('is-loaded');
        card.classList.remove('is-preview');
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
      if (c) warm(c.id);
    });
  }

  // fetch a full-size card image ahead of time (once)
  const warmed = new Set();
  function warm(id) {
    if (warmed.has(id)) return;
    warmed.add(id);
    const im = new Image();
    im.src = fullUrl(id);
  }

  // hovering a pocket starts downloading the card its slideshow will open on
  binder.addEventListener('pointerover', e => {
    const btn = e.target.closest('.pocket.has-cards');
    if (!btn) return;
    const mon = DEX[Number(btn.dataset.n) - 1];
    const list = slidesFor(mon);
    const pick = collection[mon.n];
    const first = (pick && list.find(c => c.id === pick.id)) || list[0];
    if (first) warm(first.id);
    if (list[1]) warm(list[1].id);
  });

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
