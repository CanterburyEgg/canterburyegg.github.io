(function () {
	"use strict";
	const $ = (id) => document.getElementById(id);
	const root = document.documentElement;

	/* ---------- lists ---------- */
	const LISTS = {
		disney: { h1: "Disney Animation", studio: "Walt Disney Animation Studios feature", one: "Disney animated movie", many: "Disney animated movies", sky: "stars" },
		pixar: { h1: "Pixar", studio: "Pixar feature", one: "Pixar movie", many: "Pixar movies", sky: "clouds" },
		mcu: { h1: "The MCU", studio: "Marvel Studios movie", one: "MCU movie", many: "MCU movies", sky: "embers" },
	};
	const MODES = { winner: 1, top10: 10, all: Infinity };
	const LAST_LIST = "movie-ranker-list";

	// colors and fonts for the share image (the canvas can't read the CSS theme)
	const SHARE = {
		disney: { ink: "#f6f1e4", faint: "rgba(246,241,228,0.5)", accent: "#f3cf7a", hi: "#f8dc95", deep: "#c99a3b", on: "#2a1d05", display: "italic 600 {s}px Fraunces", upper: false },
		pixar: { ink: "#13243f", faint: "rgba(19,36,63,0.55)", accent: "#ffc928", hi: "#ffd95c", deep: "#f29d00", on: "#2b1a00", display: "600 {s}px Fredoka", upper: false },
		mcu: { ink: "#f3f2f4", faint: "rgba(243,242,244,0.5)", accent: "#ec1d24", hi: "#ff4a4f", deep: "#a8070d", on: "#ffffff", display: "600 {s}px Oswald", upper: true },
	};

	let key = LISTS[root.dataset.list] ? root.dataset.list : "disney";
	let L = LISTS[key];
	let FILMS = [], IDX = {};
	let state = null, pending = null, busy = false, leaves = [], lastEval = null;
	const dataCache = {};

	/* ---------- helpers ---------- */
	function rng(seed) {
		let t = seed >>> 0;
		return function () {
			t += 0x6D2B79F5;
			let r = Math.imul(t ^ (t >>> 15), 1 | t);
			r ^= r + Math.imul(r ^ (r >>> 7), 61 | r);
			return ((r ^ (r >>> 14)) >>> 0) / 4294967296;
		};
	}
	function esc(s) { return String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]); }
	function toast(msg) {
		const t = $("toast");
		t.textContent = msg;
		t.classList.add("show");
		clearTimeout(toast._t);
		toast._t = setTimeout(() => t.classList.remove("show"), 1800);
	}
	function shuffle(a, r) { r = r || Math.random; for (let i = a.length - 1; i > 0; i--) { const j = Math.floor(r() * (i + 1)); [a[i], a[j]] = [a[j], a[i]]; } return a; }
	function pairKey(a, b) { return a < b ? a + "|" + b : b + "|" + a; }
	function snap(fn) {
		root.classList.add("theme-snap");
		fn();
		void root.offsetHeight;
		requestAnimationFrame(() => requestAnimationFrame(() => root.classList.remove("theme-snap")));
	}

	/* ---------- state (one saved run per list) ---------- */
	const storeKey = () => "movie-ranker-v1-" + key;
	const sig = () => FILMS.map((f) => f.id).join(",");
	function freshState(mode) {
		return { sig: sig(), mode: MODES[mode] ? mode : "top10", more: 0, seed: (Math.random() * 2 ** 31) | 0, duels: [], started: false, unseen: [], seenDone: false };
	}
	function save() { try { localStorage.setItem(storeKey(), JSON.stringify(state)); } catch (e) {} }
	function loadState() {
		let saved = null;
		try { saved = JSON.parse(localStorage.getItem(storeKey()) || "null"); } catch (e) {}
		if (!saved || !MODES[saved.mode]) return freshState(saved && saved.mode);
		if (saved.sig !== sig()) {
			// a new film was added to the list: keep the run, and have the newcomer sit out
			const old = saved.sig.split(",");
			if (!old.every((id) => IDX[id] !== undefined)) return freshState(saved.mode);
			const oldSet = new Set(old);
			const added = FILMS.map((f) => f.id).filter((id) => !oldSet.has(id));
			if (saved.seenDone) saved.unseen = (saved.unseen || []).concat(added);
			saved.sig = sig();
		}
		saved.unseen = saved.unseen || [];
		return saved;
	}

	/* ================= BRACKET (tournament sort, from the songbook) ================= */
	function pool() {
		const out = new Set(state.unseen);
		return FILMS.map((_, i) => i).filter((i) => !out.has(FILMS[i].id));
	}
	function target() { return Math.min(MODES[state.mode] + (state.more || 0), pool().length); }
	function buildLeaves() {
		const ids = shuffle(pool(), rng(state.seed));
		let size = 1;
		while (size < ids.length) size *= 2;
		const byes = size - ids.length;
		const out = new Array(size).fill(null);
		let p = 0;
		for (let slot = 0; slot < size / 2; slot++) {
			out[slot * 2] = ids[p++] ?? null;
			out[slot * 2 + 1] = slot < size / 2 - byes ? (ids[p++] ?? null) : null;
		}
		leaves = out;
	}
	function evaluate() {
		const memo = new Map();
		state.duels.forEach((d) => memo.set(pairKey(d.a, d.b), d.w));
		const crowned = [], taken = new Set();
		const limit = target();
		const levels = Math.log2(Math.max(leaves.length, 1));
		while (crowned.length < limit) {
			let row = leaves.map((u) => (u !== null && taken.has(u) ? null : u));
			let need = null, needLevel = Infinity;
			for (let lvl = 1; lvl <= levels; lvl++) {
				const next = [];
				for (let i = 0; i < row.length; i += 2) {
					const a = row[i], b = row[i + 1];
					if (a === undefined || b === undefined) { next.push(undefined); continue; }
					if (a === null) { next.push(b); continue; }
					if (b === null) { next.push(a); continue; }
					const w = memo.get(pairKey(FILMS[a].id, FILMS[b].id));
					if (w !== undefined) { next.push(IDX[w]); continue; }
					next.push(undefined);
					if (lvl < needLevel) { needLevel = lvl; need = [a, b]; }
				}
				row = next;
			}
			const champ = row[0];
			if (champ === undefined) return { ranks: crowned, need, level: needLevel, levels };
			if (champ === null || champ === undefined) break;
			crowned.push(champ);
			taken.add(champ);
		}
		return { ranks: crowned, need: null, level: 0, levels };
	}
	function estimate(mode) {
		const n = pool().length;
		const t = Math.min(MODES[mode || state.mode] + (mode ? 0 : state.more || 0), n);
		const lg = Math.ceil(Math.log2(Math.max(n, 2)));
		return Math.max(n - 1, 0) + Math.max(t - 1, 0) * Math.max(lg - 2, 1);
	}
	function roundName(level, levels) {
		const remaining = 2 ** (levels - level + 1);
		if (remaining === 2) return "The Final";
		if (remaining === 4) return "The Final Four";
		if (remaining === 8) return "The Elite Eight";
		if (remaining === 16) return "The Sweet Sixteen";
		return "Round of " + remaining;
	}

	/* ---------- backdrops ---------- */
	function buildSky() {
		const sky = $("sky");
		sky.innerHTML = "";
		const add = (cls, css) => { const d = document.createElement("div"); d.className = cls; d.style.cssText = css; sky.appendChild(d); };
		const R = Math.random;
		if (L.sky === "stars") {
			const n = Math.round(Math.min(window.innerWidth * window.innerHeight / 9000, 180));
			for (let i = 0; i < n; i++) {
				const size = R() < 0.85 ? 1 + R() * 1.2 : 2 + R() * 1.5;
				add("star", `left:${R() * 100}%;top:${R() * 100}%;width:${size}px;height:${size}px;--d:${3 + R() * 5}s;--delay:${-R() * 8}s;--peak:${0.4 + R() * 0.6}`);
			}
			for (let i = 0; i < 2; i++) add("shooting", `left:${55 + R() * 40}%;top:${R() * 30}%;animation-delay:${3 + i * 4.5}s`);
		} else if (L.sky === "clouds") {
			for (let i = 0; i < 9; i++) {
				const w = 180 + R() * 260, d = 140 + R() * 120;
				add("cloud", `top:${R() * 75}%;left:0;width:${w}px;height:${w * (0.28 + R() * 0.12)}px;--d:${d}s;--delay:${-R() * d}s;opacity:${0.45 + R() * 0.4}`);
			}
		} else {
			for (let i = 0; i < 42; i++) {
				const d = 10 + R() * 14;
				add("ember", `left:${R() * 100}%;--d:${d}s;--delay:${-R() * d}s;--dx:${(R() - 0.5) * 120}px;--peak:${0.3 + R() * 0.6}`);
			}
		}
	}
	function buildGallery() {
		const posters = shuffle(FILMS.map((f) => f.poster));
		const half = Math.ceil(posters.length / 2);
		[posters.slice(0, half), posters.slice(half)].forEach((list, k) => {
			const html = list.map((u) => `<img src="${esc(u)}" alt="" loading="lazy">`).join("");
			document.querySelectorAll(".gtrack")[k].innerHTML = html + html;
		});
	}

	/* ---------- screens ---------- */
	const SCREENS = ["setup", "seen", "arena", "finale"];
	function show(which) {
		SCREENS.forEach((k) => { $(k).style.display = k === which ? "block" : "none"; });
		if (which === "setup") fitIntro();
		$("gallery").classList.toggle("show", which === "setup" || which === "finale");
		requestAnimationFrame(fitLists);
		window.scrollTo({ top: 0, behavior: "smooth" });
	}
	const current = () => SCREENS.find((k) => $(k).style.display === "block");
	// Lists up to `all` rows show in full. Longer ones show `peek` rows, where the
	// fraction leaves the next row half cut off so it's clear the list scrolls.
	function fitRows(el, all, peek) {
		const rows = el.querySelectorAll(".row");
		if (!rows.length) { el.style.maxHeight = ""; return; }
		if (rows.length <= all) { el.style.maxHeight = "none"; return; }
		const k = Math.floor(peek), cut = rows[k];
		el.style.maxHeight = (cut.offsetTop - rows[0].offsetTop + cut.offsetHeight * (peek - k)) + "px";
	}
	function fitLists() {
		fitRows($("standings"), 10, 8.5);
		fitRows($("finaleList"), 7, 6.5);   // results: #4 to #10 fit; longer lists peek
	}

	function paintSeg(el, value) {
		const btns = [...el.querySelectorAll("button")];
		const k = Math.max(0, btns.findIndex((b) => b.dataset.v === value));
		btns.forEach((b, i) => b.classList.toggle("on", i === k));
		const thumb = el.querySelector(".thumb");
		thumb.style.width = `calc((100% - 8px) / ${btns.length})`;
		thumb.style.transform = `translateX(${k * 100}%)`;
	}

	function renderSetup() {
		paintSeg($("listSeg"), key);
		paintSeg($("modeSeg"), state.mode);
		$("introCopy").textContent = `Every ${L.studio}, from ${FILMS[0].title} to ${FILMS[FILMS.length - 1].title}.`;
		fitIntro();
		const n = pool().length;
		if (!state.seenDone) {
			$("modeHint").textContent = "";
			$("seenNote").innerHTML = "";
		} else {
			const picks = estimate(state.mode);
			$("modeHint").textContent = state.mode === "winner" ? `${picks} picks` : `About ${picks} picks`;
			$("seenNote").innerHTML = `You've seen ${n} of ${FILMS.length}. <button id="editSeen">Change</button>`;
			$("editSeen").addEventListener("click", () => { state.seenDone = false; state.started = true; save(); renderSeen(); show("seen"); });
		}
		$("beginBtn").textContent = state.started ? "Continue" : "Begin";
	}

	function step() {
		if (!state.seenDone) { renderSeen(); show("seen"); return; }
		lastEval = evaluate();
		if (!lastEval.need) { renderFinale(); show("finale"); return; }
		pending = lastEval.need;
		if (current() !== "arena") show("arena");
		renderDuel();
		renderBoard();
	}

	/* ================= SEEN-IT PASS ================= */
	function renderSeen() {
		const unseen = new Set(state.unseen);
		const seenCount = () => FILMS.length - state.unseen.length;
		$("seenWrap").innerHTML = `
			<div class="panel sl-head">
				<div><div class="sl-title display">Seen it?</div><div class="sl-hint">Tap any movie you haven't seen. It sits out the bracket.</div></div>
				<div class="sl-count"><b id="seenCount">${seenCount()}</b>seen of ${FILMS.length}</div>
			</div>
			<div class="sl-tools"><button id="allUnseen">Mark all unseen</button><button id="clearUnseen">Clear</button></div>
			<div class="sl-grid">${FILMS.map((f) => `
				<div class="tile${unseen.has(f.id) ? " unseen" : ""}" data-id="${esc(f.id)}">
					<img src="${esc(f.poster)}" alt="" loading="lazy"><span class="flag">Haven't seen</span>
					<div class="tinfo"><b title="${esc(f.title)}">${esc(f.title)}</b><span>${f.year}</span></div>
				</div>`).join("")}</div>
			<div class="sl-foot">
				<button class="btn ghost" id="seenBack">← Back</button>
				<button class="btn accent" id="seenStart">Start the bracket</button>
			</div>`;
		const sync = () => {
			$("seenCount").textContent = seenCount();
			$("seenStart").disabled = seenCount() < 2;
		};
		$("seenWrap").querySelectorAll(".tile").forEach((t) => t.addEventListener("click", () => {
			const id = t.dataset.id, k = state.unseen.indexOf(id);
			if (k >= 0) state.unseen.splice(k, 1); else state.unseen.push(id);
			t.classList.toggle("unseen", k < 0);
			save();
			sync();
		}));
		const setAll = (on) => {
			state.unseen = on ? FILMS.map((f) => f.id) : [];
			$("seenWrap").querySelectorAll(".tile").forEach((t) => t.classList.toggle("unseen", on));
			save();
			sync();
		};
		$("allUnseen").addEventListener("click", () => setAll(true));
		$("clearUnseen").addEventListener("click", () => setAll(false));
		$("seenBack").addEventListener("click", goHome);
		$("seenStart").addEventListener("click", () => {
			if (seenCount() < 2) return;
			state.seenDone = true;
			state.more = 0;
			save();
			buildLeaves();
			step();
		});
		sync();
	}

	/* ================= DUEL ================= */
	function card(u, side) {
		const f = FILMS[u];
		return `<div class="card" data-side="${side}" data-u="${u}">
			<div class="card-bg" style="background-image:url('${esc(f.poster)}')"></div>
			<div class="card-inner">
				<div class="poster"><img src="${esc(f.poster)}" alt=""></div>
				<div class="meta"><h2 class="display" title="${esc(f.title)}">${esc(f.title)}</h2><div class="yr">${f.year}</div></div>
			</div>
		</div>`;
	}
	function fitTitles() {
		const small = window.innerWidth <= 640;
		document.querySelectorAll(".card .meta h2").forEach((h) => {
			let size = small ? 18 : 28;
			h.style.fontSize = size + "px";
			while (h.scrollWidth > h.clientWidth && size > (small ? 12 : 16)) { size -= 1; h.style.fontSize = size + "px"; }
		});
	}
	window.addEventListener("resize", fitTitles);
	// the intro sentence stays on one line: shrink it until it fits the panel.
	// On screens too narrow for that at a readable size, it wraps instead.
	function fitIntro() {
		const p = $("introCopy");
		if (!p.offsetParent) return;
		let size = 15;
		p.style.whiteSpace = "nowrap";
		p.style.fontSize = size + "px";
		while (p.scrollWidth > p.clientWidth && size > 11) { size -= 0.5; p.style.fontSize = size + "px"; }
		if (p.scrollWidth > p.clientWidth) { p.style.whiteSpace = "normal"; p.style.fontSize = "14px"; }
	}
	window.addEventListener("resize", fitIntro);
	if (document.fonts && document.fonts.ready) document.fonts.ready.then(fitIntro);

	function renderDuel() {
		const [a, b] = pending;
		const duel = $("duel");
		duel.innerHTML = card(a, "L") + `<div class="vs">vs</div>` + card(b, "R");
		duel.querySelectorAll(".card").forEach((c) => c.addEventListener("click", () => choose(Number(c.dataset.u), c)));
		fitTitles();
		if (document.fonts && document.fonts.ready) document.fonts.ready.then(fitTitles);

		const done = state.duels.length;
		const ev = lastEval;
		$("stageTitle").textContent = ev.ranks.length === 0 ? roundName(ev.level, ev.levels) : `Who's #${ev.ranks.length + 1}?`;
		const est = Math.max(estimate(), done + 1);
		$("stageCount").textContent = `Pick ${done + 1} of ~${est}`;
		$("stageFill").style.width = Math.min(done / est * 100, 100) + "%";
		$("undoBtn").disabled = done === 0;
	}
	function burst(el) {
		const r = el.getBoundingClientRect();
		const cx = r.left + r.width / 2, cy = r.top + r.height / 3;
		for (let i = 0; i < 16; i++) {
			const s = document.createElement("div");
			s.className = "sparkle";
			const ang = Math.random() * Math.PI * 2, dist = 60 + Math.random() * 120;
			s.style.left = cx + "px"; s.style.top = cy + "px";
			s.style.setProperty("--dx", Math.cos(ang) * dist + "px");
			s.style.setProperty("--dy", Math.sin(ang) * dist + "px");
			document.body.appendChild(s);
			setTimeout(() => s.remove(), 950);
		}
	}
	function choose(u, el) {
		if (busy || !pending) return;
		busy = true;
		const [a, b] = pending;
		const before = lastEval.ranks.length;
		state.duels.push({ a: FILMS[a].id, b: FILMS[b].id, w: FILMS[u].id });
		save();
		$("duel").querySelectorAll(".card").forEach((c) => c.classList.add(Number(c.dataset.u) === u ? "won" : "lost"));
		const winEl = el || $("duel").querySelector(`.card[data-u="${u}"]`);
		if (winEl) burst(winEl);
		setTimeout(() => {
			busy = false;
			step();
			if (lastEval.ranks.length > before) toast(`${FILMS[lastEval.ranks[lastEval.ranks.length - 1]].title} takes #${lastEval.ranks.length}`);
		}, 480);
	}
	function undo() {
		if (!state.duels.length || !state.seenDone) return;
		state.duels.pop();
		save();
		show("arena");
		step();
		toast("Undone");
	}

	/* ---------- standings ---------- */
	function rowHTML(u, n, cls) {
		const f = FILMS[u];
		return `<div class="row r${n}${cls || ""}"><div class="n">${n}</div><img src="${esc(f.poster)}" alt=""><div class="rt"><b>${esc(f.title)}</b><span>${f.year}</span></div></div>`;
	}
	function renderBoard() {
		const list = $("standings");
		const ranks = lastEval.ranks;
		let html = "";
		for (let k = 0; k < target(); k++) {
			html += ranks[k] !== undefined ? rowHTML(ranks[k], k + 1)
				: `<div class="row unplayed"><div class="n">${k + 1}</div><div class="ph"></div><div class="rt"></div></div>`;
		}
		list.innerHTML = html;
		fitLists();
	}

	/* ---------- results ---------- */
	function isSolo() { return state.mode === "winner" && !state.more; }
	function renderFinale() {
		$("finaleList").scrollTop = 0;
		const ev = lastEval || evaluate();
		const st = ev.ranks;
		const finished = !ev.need;
		const n = pool().length;
		const more = $("moreBtn");
		more.textContent = !finished ? "Back to picking" : target() < n ? "Find 5 more" : "";
		more.style.display = more.textContent ? "" : "none";
		$("undoBtn2").disabled = !state.duels.length;
		$("shareBtn").style.display = st.length ? "" : "none";
		$("copyBtn").style.display = st.length ? "" : "none";
		const short = state.mode !== "all" && MODES[state.mode] > n;
		$("finaleNote").textContent = short && finished ? `You've seen ${n}, so here's all of them, ranked.` : "";
		if (!st.length) {
			$("finaleEyebrow").textContent = "";
			$("finaleTitle").textContent = state.duels.length ? "Nothing's decided yet" : "No picks yet";
			$("finaleTop").innerHTML = "";
			$("finaleList").innerHTML = "";
			return;
		}
		const sofar = finished ? "" : " · so far";
		if (isSolo()) {
			const f = FILMS[st[0]];
			$("finaleEyebrow").textContent = `Your favorite ${L.one}${sofar}`;
			$("finaleTitle").textContent = f.title;
			$("finaleTop").innerHTML = `<div class="champion"><img src="${esc(f.poster)}" alt=""><span>${f.year}</span></div>`;
			$("finaleList").innerHTML = "";
		} else {
			$("finaleEyebrow").textContent = finished ? "Your ranking" : "So far";
			$("finaleTitle").textContent = state.mode === "all" && finished ? `All ${st.length} ${L.many}` : `Your top ${st.length} ${L.many}`;
			$("finaleTop").innerHTML = `<div class="podium">${[1, 0, 2].map((k) => {
				if (st[k] === undefined) return "<div></div>";
				const f = FILMS[st[k]];
				return `<div class="pod p${k + 1}"><div class="medal">${k + 1}</div><img src="${esc(f.poster)}" alt=""><b title="${esc(f.title)}">${esc(f.title)}</b><span>${f.year}</span></div>`;
			}).join("")}</div>`;
			$("finaleList").innerHTML = st.slice(3).map((u, k) => rowHTML(u, k + 4)).join("");
		}
		requestAnimationFrame(fitLists);
	}
	function shareHeadline(count) {
		return count === 1 && isSolo() ? `My favorite ${L.one}` : `My top ${count} ${L.many}`;
	}
	function listText() {
		const st = (lastEval || evaluate()).ranks;
		return shareHeadline(st.length) + "\n" + st.map((u, k) => `${k + 1}. ${FILMS[u].title} (${FILMS[u].year})`).join("\n");
	}

	/* ================= SHARE IMAGE ================= */
	function loadImg(src) {
		return new Promise((res) => {
			const im = new Image();
			im.onload = () => res(im);
			im.onerror = () => res(null);
			im.src = src;
		});
	}
	function rr(ctx, x, y, w, h, r) {
		ctx.beginPath();
		ctx.moveTo(x + r, y);
		ctx.arcTo(x + w, y, x + w, y + h, r);
		ctx.arcTo(x + w, y + h, x, y + h, r);
		ctx.arcTo(x, y + h, x, y, r);
		ctx.arcTo(x, y, x + w, y, r);
		ctx.closePath();
	}
	function fitText(ctx, text, maxW) {
		if (ctx.measureText(text).width <= maxW) return text;
		let t = text;
		while (t.length > 1 && ctx.measureText(t + "…").width > maxW) t = t.slice(0, -1);
		return t.trimEnd() + "…";
	}
	function paintBackdrop(ctx, W, H) {
		const R = rng(7);
		let g;
		if (key === "disney") {
			g = ctx.createLinearGradient(0, 0, 0, H);
			g.addColorStop(0, "#070b1f"); g.addColorStop(0.55, "#121a3f"); g.addColorStop(1, "#2a2565");
			ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
			g = ctx.createRadialGradient(W / 2, H * 1.05, 0, W / 2, H * 1.05, W * 0.9);
			g.addColorStop(0, "rgba(243,207,122,0.22)"); g.addColorStop(1, "rgba(243,207,122,0)");
			ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
			for (let i = 0; i < 170; i++) {
				ctx.fillStyle = `rgba(255,255,255,${0.15 + R() * 0.6})`;
				ctx.beginPath(); ctx.arc(R() * W, R() * H, 0.6 + R() * 1.6, 0, Math.PI * 2); ctx.fill();
			}
		} else if (key === "pixar") {
			g = ctx.createLinearGradient(0, 0, 0, H);
			g.addColorStop(0, "#6ec3f5"); g.addColorStop(0.45, "#a9dcfa"); g.addColorStop(1, "#e3f4ff");
			ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
			g = ctx.createRadialGradient(W * 0.85, 0, 0, W * 0.85, 0, W * 0.7);
			g.addColorStop(0, "rgba(255,244,200,0.9)"); g.addColorStop(1, "rgba(255,244,200,0)");
			ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
			for (let i = 0; i < 10; i++) {
				const cx = R() * W, cy = R() * H, rad = 80 + R() * 120;
				for (let k = 0; k < 4; k++) {
					const x = cx + (k - 1.5) * rad * 0.7, y = cy + (k % 2 ? -rad * 0.2 : 0);
					g = ctx.createRadialGradient(x, y, 0, x, y, rad);
					g.addColorStop(0, "rgba(255,255,255,0.55)"); g.addColorStop(1, "rgba(255,255,255,0)");
					ctx.fillStyle = g; ctx.fillRect(x - rad, y - rad, rad * 2, rad * 2);
				}
			}
		} else {
			g = ctx.createLinearGradient(0, 0, 0, H);
			g.addColorStop(0, "#08070a"); g.addColorStop(0.6, "#121015"); g.addColorStop(1, "#1b0d10");
			ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
			[[W / 2, H * 1.05, W, 0.32], [W, 0, W * 0.7, 0.3], [0, H * 0.25, W * 0.6, 0.25]].forEach(([x, y, r, a]) => {
				g = ctx.createRadialGradient(x, y, 0, x, y, r);
				g.addColorStop(0, `rgba(236,29,36,${a})`); g.addColorStop(1, "rgba(236,29,36,0)");
				ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
			});
		}
	}
	function drawPoster(ctx, T, im, x, y, w, rank) {
		const h = w * 1.5, r = Math.round(w * 0.06);
		ctx.save();
		ctx.shadowColor = "rgba(0,0,0,0.45)"; ctx.shadowBlur = 40; ctx.shadowOffsetY = 18;
		rr(ctx, x, y, w, h, r); ctx.fillStyle = "#222"; ctx.fill();
		ctx.restore();
		ctx.save();
		rr(ctx, x, y, w, h, r); ctx.clip();
		if (im) ctx.drawImage(im, x, y, w, h);
		ctx.restore();
		if (rank === 1) {
			ctx.save(); ctx.lineWidth = 6; ctx.strokeStyle = T.accent; ctx.shadowColor = T.accent; ctx.shadowBlur = 30;
			rr(ctx, x - 3, y - 3, w + 6, h + 6, r + 3); ctx.stroke(); ctx.restore();
		}
		if (rank) {
			const br = Math.max(24, Math.round(w * 0.11));
			const cx = x + br * 0.55 + 10, cy = y + br * 0.55 + 10;
			const g = ctx.createRadialGradient(cx - br * 0.3, cy - br * 0.3, 0, cx, cy, br);
			g.addColorStop(0, T.hi); g.addColorStop(0.6, T.accent); g.addColorStop(1, T.deep);
			ctx.save();
			ctx.shadowColor = "rgba(0,0,0,0.5)"; ctx.shadowBlur = 12;
			ctx.beginPath(); ctx.arc(cx, cy, br, 0, Math.PI * 2); ctx.fillStyle = g; ctx.fill();
			ctx.restore();
			ctx.fillStyle = T.on; ctx.textAlign = "center"; ctx.textBaseline = "middle";
			ctx.font = T.display.replace("{s}", Math.round(br * 1.15));
			ctx.fillText(String(rank), cx, cy + br * 0.06);
		}
	}
	async function drawShare() {
		const T = SHARE[key];
		const st = (lastEval || evaluate()).ranks.slice(0, 10);
		const films = st.map((u) => FILMS[u]);
		const solo = isSolo() || films.length === 1;
		const headline = (T.upper ? (s) => s.toUpperCase() : (s) => s)(shareHeadline(films.length));
		await Promise.all([document.fonts.load(T.display.replace("{s}", 60)), document.fonts.load("600 24px Inter")]).catch(() => {});
		const imgs = await Promise.all(films.map((f) => loadImg(f.poster)));
		const W = 1080, PAD = 64, GAP = 28;
		const credit = "canterburyegg.github.io/movie-ranker";

		// layout pass: rows of the pyramid (1, 2, 3, 4), then total height
		const rows = solo ? [[0]] : [[0], [1, 2], [3, 4, 5], [6, 7, 8, 9]].map((r) => r.filter((i) => i < films.length)).filter((r) => r.length);
		const widths = solo ? [560] : [340, 260, 196, 196];
		const label = solo ? [0] : [32, 26, 21, 21];   // name size per row
		const lift = [30, 18, 16, 16];                   // gap between poster and name (#1 has a glowing ring)
		let H = PAD + 72 + 64;
		rows.forEach((r, k) => { H += widths[k] * 1.5 + (label[k] ? lift[k] + label[k] * 1.3 : 0) + 34; });
		if (solo) H += 130;
		H += 60;

		const cv = document.createElement("canvas");
		cv.width = W; cv.height = Math.round(H);
		const ctx = cv.getContext("2d");
		paintBackdrop(ctx, W, H);

		let y = PAD;
		ctx.fillStyle = T.ink; ctx.textAlign = "center"; ctx.textBaseline = "top";
		ctx.font = T.display.replace("{s}", 60);
		ctx.fillText(fitText(ctx, headline, W - PAD * 2), W / 2, y);
		y += 72 + 64;

		rows.forEach((r, k) => {
			const w = widths[k], total = r.length * w + (r.length - 1) * GAP;
			let x = (W - total) / 2;
			r.forEach((i) => {
				drawPoster(ctx, T, imgs[i], x, y, w, solo ? 0 : i + 1);
				if (label[k]) {
					ctx.fillStyle = T.ink; ctx.textAlign = "center"; ctx.textBaseline = "top";
					ctx.font = T.display.replace("{s}", label[k]);
					ctx.fillText(fitText(ctx, films[i].title, w + GAP - 6), x + w / 2, y + w * 1.5 + lift[k]);
				}
				x += w + GAP;
			});
			y += w * 1.5 + (label[k] ? lift[k] + label[k] * 1.3 : 0) + 34;
		});
		if (solo) {
			ctx.fillStyle = T.ink; ctx.textAlign = "center"; ctx.textBaseline = "top";
			ctx.font = T.display.replace("{s}", 50);
			ctx.fillText(fitText(ctx, T.upper ? films[0].title.toUpperCase() : films[0].title, W - PAD * 2), W / 2, y);
			ctx.fillStyle = T.faint; ctx.font = "500 26px Inter";
			ctx.fillText(String(films[0].year), W / 2, y + 70);
			y += 130;
		}
		ctx.fillStyle = T.faint; ctx.font = "500 22px Inter"; ctx.textAlign = "center"; ctx.textBaseline = "top";
		ctx.fillText(credit, W / 2, H - 60);
		return cv;
	}
	let shareURL = null, shareBlob = null;
	async function openShare() {
		$("sharePreview").innerHTML = `<div class="loading">Developing…</div>`;
		shareBlob = null;
		$("shareModal").classList.add("open");
		$("scrim").classList.add("open");
		const cv = await drawShare();
		const blob = await new Promise((res) => cv.toBlob(res, "image/png"));
		if (shareURL) URL.revokeObjectURL(shareURL);
		shareURL = URL.createObjectURL(blob);
		const name = `${key}-${isSolo() ? "favorite" : "top-" + Math.min(10, lastEval.ranks.length)}.png`;
		$("sharePreview").innerHTML = `<img src="${shareURL}" alt="Your ranking">`;
		$("shareDownload").href = shareURL;
		$("shareDownload").download = name;
		shareBlob = blob;
	}
	function closeShare() {
		$("shareModal").classList.remove("open");
		$("scrim").classList.remove("open");
	}

	/* ---------- switching lists ---------- */
	async function loadList(k) {
		if (!dataCache[k]) {
			const r = await fetch(`data/${k}.json`, { cache: "no-cache" });
			if (!r.ok) throw new Error("HTTP " + r.status);
			dataCache[k] = await r.json();
		}
		return dataCache[k];
	}
	async function useList(k) {
		applyList(k, await loadList(k));
	}
	// Switch lists with a whole-page crossfade. `after` renders the new screen, so it
	// lands inside the same transition. The snap class keeps individual elements from
	// animating on their own; the page fades as one picture.
	const FADE_MS = 600;
	async function switchList(k, after) {
		const data = await loadList(k);
		const swap = () => { applyList(k, data); after(); };
		const calm = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
		if (calm) { swap(); return; }
		if (document.startViewTransition) {
			document.startViewTransition(swap);
			return;
		}
		// older browsers: fade the page out, swap, fade back in
		root.classList.add("list-fading");
		setTimeout(() => {
			swap();
			requestAnimationFrame(() => requestAnimationFrame(() => root.classList.remove("list-fading")));
		}, FADE_MS / 2);
	}
	function applyList(k, data) {
		key = k;
		L = LISTS[k];
		FILMS = data.films;
		IDX = {};
		FILMS.forEach((f, i) => { IDX[f.id] = i; });
		state = loadState();
		buildLeaves();
		pending = null;
		lastEval = null;
		try { localStorage.setItem(LAST_LIST, k); } catch (e) {}
		if (location.hash !== "#" + k) history.replaceState(null, "", "#" + k);
		snap(() => {
			root.setAttribute("data-list", k);
			$("homeTitle").textContent = L.h1;
			document.title = `${L.h1} Ranker`;
			if (window.movieRankerIcon && $("favicon")) $("favicon").href = window.movieRankerIcon(k);
			buildSky();
			buildGallery();
		});
	}
	function resumeOrSetup() {
		if (state.started) step();
		else { renderSetup(); show("setup"); }
	}

	/* ---------- wiring ---------- */
	function bindSeg(id, onPick) {
		$(id).querySelectorAll("button").forEach((b) => b.addEventListener("click", () => onPick(b.dataset.v)));
	}
	bindSeg("listSeg", async (v) => {
		if (v === key) return;
		await switchList(v, () => { renderSetup(); fitIntro(); });
	});
	bindSeg("modeSeg", (v) => {
		state.mode = v;
		state.more = 0;
		save();
		renderSetup();
	});
	$("beginBtn").addEventListener("click", () => {
		state.started = true;
		save();
		step();
	});
	const goHome = () => { pending = null; renderSetup(); show("setup"); };
	$("homeBtn").addEventListener("click", goHome);
	$("homeTitle").addEventListener("click", () => { if (current() !== "setup") goHome(); });
	$("undoBtn").addEventListener("click", undo);
	$("undoBtn2").addEventListener("click", undo);
	$("finishBtn").addEventListener("click", () => { lastEval = evaluate(); renderFinale(); show("finale"); });
	$("moreBtn").addEventListener("click", () => {
		if (lastEval && !lastEval.need) state.more = (state.more || 0) + 5;
		save();
		show("arena");
		step();
	});
	$("copyBtn").addEventListener("click", () => {
		navigator.clipboard.writeText(listText()).then(() => toast("Copied"), () => toast("Couldn't copy"));
	});
	$("shareBtn").addEventListener("click", openShare);
	$("shareClose").addEventListener("click", closeShare);
	$("scrim").addEventListener("click", closeShare);
	$("shareCopy").addEventListener("click", () => {
		if (!shareBlob) return;
		if (!navigator.clipboard || !window.ClipboardItem) { toast("Copying images isn't supported here. Try Download"); return; }
		navigator.clipboard.write([new ClipboardItem({ "image/png": shareBlob })])
			.then(() => toast("Image copied"), () => toast("Couldn't copy the image"));
	});
	const reset = () => {
		if (!confirm("Start over? This clears every pick and your seen list.")) return;
		state = freshState(state.mode);
		buildLeaves();
		save();
		renderSetup();
		show("setup");
	};
	$("resetBtn").addEventListener("click", reset);
	$("resetBtn2").addEventListener("click", reset);
	document.addEventListener("keydown", (e) => {
		if (e.metaKey || e.ctrlKey || e.altKey) return;
		const k = e.key;
		if (k === "Escape") { closeShare(); return; }
		if ($("shareModal").classList.contains("open")) return;
		if (k === "z" || k === "Z") { if (current() === "arena" || current() === "finale") { e.preventDefault(); undo(); } return; }
		if (current() !== "arena" || !pending) return;
		if (k === "ArrowLeft" || k === "1") { e.preventDefault(); choose(pending[0]); }
		else if (k === "ArrowRight" || k === "2") { e.preventDefault(); choose(pending[1]); }
	});
	window.addEventListener("hashchange", async () => {
		const k = location.hash.replace("#", "");
		if (!LISTS[k] || k === key) return;
		await switchList(k, resumeOrSetup);
	});

	/* ---------- boot ---------- */
	useList(key).then(() => {
		$("loading").style.display = "none";
		resumeOrSetup();
	}).catch((err) => {
		$("loading").textContent = "Couldn't load the movie list";
		console.error(err);
	});
})();
