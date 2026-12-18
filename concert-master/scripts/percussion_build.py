"""Percussion chart builder, shared by every song (user, Dec 14: "bring those over obviously" -- the rules worked out for
Sevens' Percussion chart, Dec 9-10, for any song's drums). Input: the drum hits (start, end, code, written roll) and the
mallet staves, in score seconds, plus the score's bar grid; output: the staves the Percussion chart's lead picker reads
(sections.percussion_lead): one "Drums" staff, each hit keyed to its drum, and the mallet staves.

Drum codes: BD bass drum, SD snare, RC ride / hi-hat (the cymbal pattern), CC crash, GG gong / china, T1 T2 TH TL toms
and timbales, TIMP1-3 the timpani by pitch (F, J, K). Keys (user, Dec 9): bass drum D; cymbals F; snare J; toms,
timbales and timpani spread by pitch over F, J, K.

The rules, as the user set them for Sevens:
  - the line, bar by bar: the snare / bass drum wherever they play a figure; else the toms, timbales or timpani; else
    the cymbal pattern; the timpani lead a bar where its running figure outnumbers the snare and bass drum;
  - a drum struck with a line note is a chord on it (its own key); a lone hit with no line note is a note of its own;
  - quick runs on one drum alternate hands, D with K, F with J, landing on the drum's own key; a quick run with the
    bass drum on both ends drops the last bass drum;
  - rolls: a written roll, or a burst faster than sixteenths, is one roll note on two keys (the drum's and the drum
    struck with it, else its hand partner), left hand first; a roll under ROLL_MIN is a hold;
  - big band drum chords: a bar where every line note is struck by three or more drums at once plays them all;
  - no chord on a key the line struck a sixteenth or less before;
  - the tambourine fills the hand drums' groove (its hits off the groove's notes, on F);
  - a chord whose line note repeats the key a sixteenth before moves that note one key in (D DJ K -> D FJ K);
  - the darabuka carries the groove where it plays a figure, the bass drum only adding chords under it;
  - a band chord inside a quick run goes on the run's first and last notes only;
  - by-ear corrections (<song>.percussion_corrections.json): 'line' (a family carries the line), 'add_hits',
    'interject' (one drum's hits between the line's notes), 'chords' (forced chord keys).
"""

# (Arabesque's hand drums, user, Dec 15, "those keys work for me": darabuka low hit D, high slap J; congas low F, high K
# (its own key, not the slap's J -- user, Dec 18: "any way to get a few more Ks in the chart meaningfully?");
# tambourine F, with the cymbal pattern)
DRUM_LANE = {"BDi": 0, "TBi": 1, "BD": 0, "RC": 1, "CC": 3, "GG": 3, "SD": 2, "T2": 1, "T1": 3, "TL": 2, "TH": 3,
             "DL": 0, "DH": 2, "CL": 1, "CH": 3, "TB": 1}
PRIORITY = {"BD": 0, "SD": 1, "T1": 2, "T2": 2, "TH": 2, "TL": 2, "TIMP": 3, "CC": 4, "GG": 4, "RC": 5,
            "DL": 0, "DH": 1, "CL": 2, "CH": 2, "TB": 5}
PARTNER = {0: 3, 3: 0, 1: 2, 2: 1}
STICK_GAP = 0.2
ROLL_MIN = 0.6
TIE_GAP = 0.2
ROLL_GAP = 0.1
SIXTEENTH = 0.16
P1 = {"SD", "BD", "DL", "DH"}  # (the darabuka is Arabesque's snare: the groove)
TIMB = {"TH", "TL"}
CYM = {"RC", "CC", "GG", "TB"}


def _spans(entries, key):
    out = {}
    for e in entries:
        a_, _, b_ = str(e["measures"]).partition("-")
        for j in range(int(a_), int(b_ or a_) + 1):
            out[j] = key(e)
    return out


def code_for(instrument: str, part: str = "") -> str | None:
    """A drum's code from its instrument name (MusicXML / Flat.io drum-kit names), or None for a non-drum."""
    s = f"{instrument} {part}".lower()
    i = instrument.lower()
    if "timpani" in part.lower():
        return "TIMP"
    if "bass drum" in i or "kick" in i:
        return "BD"
    if "snare" in i or "side stick" in i or "rim" in i:
        return "SD"
    if "hi-hat" in i or "hihat" in i or "ride" in i or "cowbell" in i or "triangle" in i:
        return "RC"
    if "crash" in i or "splash" in i or "suspended" in i or "cymbal" in i and "chin" not in i:
        return "CC"
    if "china" in i or "chinese" in i or "gong" in i or "tam" in i:
        return "GG"
    if "timbale" in i:
        return "TH" if "high" in i else "TL"
    if "tom" in i:
        return "TOM"  # (spread by pitch later)
    if "drum" in s:
        return "SD"
    return None


def build(drum_hits, mallets, grid, corr=None, rolls=None, ghost_bars=frozenset(), late_hits=(), log=print):
    """drum_hits: [(start, end, code, is_roll)]; mallets: {label: [note dicts, '_roll' on written rolls]};
    grid: [(bar, s0, s1, num, den)]. Returns [{"name": "Drums", "notes": [...]}, mallet staves...]."""
    corr = corr or {}
    G = {m[0]: m for m in grid}
    ROLLS = set(rolls or ())
    for st, en, code, is_roll in drum_hits:
        if is_roll:
            ROLLS.add((round(st, 4), code))
    hits = [(st, en, code) for st, en, code, _ in drum_hits]

    INTERJECT = _spans(corr.get("interject", []), lambda e: (e["drum"], bool(e.get("beats_only"))))
    LINE_BARS = _spans(corr.get("line", []), lambda e: e["line"])

    def bar_no(t):
        return next((m[0] for m in grid if m[1] - 0.02 <= t < m[2] - 0.02), None)

    def sixteenth(t):
        m_ = G.get(bar_no(t))
        return (m_[2] - m_[1]) / (m_[3] * 16 / m_[4]) if m_ else 0.125

    # Mallet rolls: a roll on two notes at once is a roll on two keys (roll key 9 = the engine picks the other hand);
    # a one-note roll, or any roll under ROLL_MIN, is a hold. A note tied into a roll on the same pitch is struck once.
    mallets = {k: [dict(n) for n in v] for k, v in mallets.items()}
    for label, ns_ in mallets.items():
        drop = set()
        for i_, n_ in enumerate(ns_):
            if not n_.get("_roll"):
                continue
            tied = [k_ for k_, m_ in enumerate(ns_) if k_ != i_ and not m_.get("_roll") and not m_.get("is_grace")
                    and m_["midi"] == n_["midi"] and 0 < n_["start"] - m_["start"] <= TIE_GAP]
            if tied:
                k_ = max(tied, key=lambda q: ns_[q]["start"])
                n_["start"] = ns_[k_]["start"]
                drop.add(k_)
        mallets[label] = [n_ for k_, n_ in enumerate(ns_) if k_ not in drop]
    for label, ns_ in mallets.items():
        drop = set()
        for i_, n_ in enumerate(ns_):
            if not n_.get("_roll"):
                continue
            pair = [k_ for k_, m_ in enumerate(ns_) if k_ != i_ and m_.get("_roll") and abs(m_["start"] - n_["start"]) < 0.01]
            if pair and all(ns_[k_]["midi"] < n_["midi"] for k_ in pair):
                drop.update(pair)
                if n_["end"] - n_["start"] >= ROLL_MIN:
                    n_["roll_lane"] = 9
                else:
                    n_["roll_hold"] = True
            elif n_["end"] - n_["start"] > 0.2:
                n_["roll_hold"] = True
        mallets[label] = [dict((k2, v2) for k2, v2 in n_.items() if k2 != "_roll") for k_, n_ in enumerate(ns_) if k_ not in drop]

    for e in corr.get("add_hits", []):
        m_ = G[int(e["measure"])]
        L_ = m_[3] * 16 / m_[4]
        t_ = m_[1] + (m_[2] - m_[1]) * float(e["sixteenth"]) / L_
        hits.append((t_, t_ + 0.1, e["drum"]))
    # (hits added after the corrections -- the timpani, as Sevens' build had them)
    for st, en, code, is_roll in late_hits:
        hits.append((st, en, code))
        if is_roll:
            ROLLS.add((round(st, 4), code))

    def fam(code, j=None):
        if j in ghost_bars and code in TIMB:
            return "timb"
        return "p1" if code in P1 else "cym" if code in CYM else "drum"

    def lane_of(code):
        return int(code[4:]) if code.startswith("TIMP") else DRUM_LANE[code]

    bars = {}
    for h in hits:
        j = next((m[0] for m in grid if m[1] - 0.02 <= h[0] < m[2] - 0.02), None)
        if j is not None:
            bars.setdefault(j, []).append(h)

    TIMP_BARS, TUTTI, TUTTI_BARS = [], [], []
    FILL_CAND = []
    line_hits = []  # (start, end, code, chord_code or None)
    prev_lead = None
    for j in sorted(bars):
        hs = sorted(bars[j], key=lambda h: h[0])
        groups = {k_: [h for h in hs if fam(h[2], j) == k_] for k_ in ("p1", "drum", "cym", "timb")}

        def figure(g):
            return len(g) >= 3 or any(h[1] - h[0] > 0.3 for h in g)
        ORDER = ("p1", "cym", "drum")  # (the cymbal pattern is what you hear over a timpani roll: Sevens 0:21)
        lead = next((k for k in ORDER if groups[k] and figure(groups[k])), None) or next((k for k in ORDER if groups[k]), None)
        # (toms or timbales with a figure of their own lead ahead of the cymbal pattern -- the cymbal leads over the timpani
        # only: user, Dec 15, Ride 0:45, the snare part's toms under the ride bell; "LGTM")
        if lead == "cym" and len([h for h in groups["drum"] if not h[2].startswith("TIMP")]) >= 3:
            lead = "drum"
        n_timp = sum(1 for h in groups["drum"] if h[2].startswith("TIMP"))
        timp_led = n_timp >= 6 and len(groups["p1"]) < n_timp
        if timp_led:
            lead = "drum"
        if groups["timb"]:
            lead = "timb"
        if j in LINE_BARS and groups.get(LINE_BARS[j]):
            lead = LINE_BARS[j]
        main = groups[lead]
        # (where the darabuka plays a figure, it carries the groove and the bass drum -- on the same D as its low hit --
        # only adds chords under it: the two mixed put stray keys in the groove, user, Dec 18, Arabesque Percussion 2:29
        # "this fill is a nightmare. It seems so random", 4:28 "really hard to find the groove")
        # (its own hits between the darabuka's stay in the line -- the bass drum's sixteenths on beat 4 and the like:
        # user, Dec 18, 2:42 "REALLY audible. I'd like to catch that", 3:16 / 5:37 "I'm missing its hits")
        bd_under = []
        if lead == "p1" and sum(1 for h in main if h[2] in ("DL", "DH")) >= 3:
            dar = [h for h in main if h[2] in ("DL", "DH")]
            bd_under = [h for h in main if h[2] == "BD" and any(abs(h[0] - q[0]) < 0.03 for q in dar)]
            main = [h for h in main if h not in bd_under]
        cnt = {}
        for h in main:
            cnt[h[2]] = cnt.get(h[2], 0) + 1
        main.sort(key=lambda h: (round(h[0], 2), -cnt[h[2]], PRIORITY.get(h[2][:4] if h[2].startswith("TIMP") else h[2], 9)))
        notes_j = []
        for h in main:
            if notes_j and abs(h[0] - notes_j[-1][0]) < 0.03:
                if notes_j[-1][3] is None and lane_of(h[2]) != lane_of(notes_j[-1][2]):
                    notes_j[-1] = (notes_j[-1][0], notes_j[-1][1], notes_j[-1][2], h[2])
                continue
            notes_j.append((h[0], h[1], h[2], None))
        for h in bd_under:
            on = next((i for i, n in enumerate(notes_j) if abs(n[0] - h[0]) < 0.03), None)
            if on is not None and notes_j[on][3] is None and lane_of(notes_j[on][2]) != lane_of("BD"):
                notes_j[on] = notes_j[on][:3] + ("BD",)
        rolls_j = [(a_, b_) for a_, b_, c_, _ in notes_j if b_ - a_ > 0.3]
        notes_j = [n for n in notes_j if not any(a_ + 0.03 < n[0] < b_ - 0.03 for a_, b_ in rolls_j)]
        # (the tambourine fills the hand drums' groove: wherever the darabuka leads a bar, the tambourine's hits that don't
        # land on a groove note go in between, on its own key, sixteenths and rolls too -- user, Dec 18, Arabesque
        # Percussion 1:09, "it feels really empty without it", "D J FFJ is a playable pattern"; 1:38, "a tamb fill in
        # the dead space here that I'm definitely missing")
        if lead == "p1" and j not in INTERJECT:
            # (a held drum note that isn't a full roll -- not written as one, or too short to play as one -- doesn't keep the tambourine out: it lets go at the tambourine's
            # first hit inside it -- user, Dec 18, 2:26, "I hear tambs through this J hold")
            real_rolls = [(a_, b_) for a_, b_, c_, _ in notes_j if b_ - a_ >= ROLL_MIN and (round(a_, 4), c_) in ROLLS]
            for h in hs:
                if h[2] == "TB" and not any(abs(n[0] - h[0]) < 0.03 for n in notes_j) and \
                        not any(a_ + 0.03 < h[0] < b_ - 0.03 for a_, b_ in real_rolls):
                    notes_j.append((h[0], h[1], "TBi", None))
                    if (round(h[0], 4), "TB") in ROLLS:
                        ROLLS.add((round(h[0], 4), "TBi"))
            notes_j.sort(key=lambda n: n[0])
            for k_ in range(len(notes_j) - 1):
                a_, b_, c_, ch_ = notes_j[k_]
                nxt = notes_j[k_ + 1][0]
                if c_ != "TBi" and b_ > nxt and not ((round(a_, 4), c_) in ROLLS and b_ - a_ >= ROLL_MIN):
                    notes_j[k_] = (a_, max(a_ + 0.05, nxt - 0.05), c_, ch_)
        if j in INTERJECT:
            drum_i, beats_only = INTERJECT[j]
            m_ = G[j]
            b16 = (m_[2] - m_[1]) / (m_[3] * 16 / m_[4])
            for h in hs:
                x16 = (h[0] - m_[1]) / b16
                on_beat = abs(x16 - 4 * round(x16 / 4)) < 0.2
                if h[2] == drum_i and (on_beat or not beats_only) and not any(abs(n[0] - h[0]) < 0.03 for n in notes_j):
                    notes_j.append((h[0], h[1], h[2] + "i", None))
            notes_j.sort(key=lambda n: n[0])
        t_first = min(n[0] for n in notes_j) if notes_j else 99
        t_last = max(n[1] for n in notes_j) if notes_j else -99
        for k, g in groups.items():
            if k == lead or lead == "timb":
                continue
            for h in g:
                lone = not any(o is not h and abs(o[0] - h[0]) < 0.3 for o in g)
                if timp_led and h[2] == "SD":
                    continue
                on = next((i for i, n in enumerate(notes_j) if abs(n[0] - h[0]) < 0.03), None)
                if on is not None:
                    if lone and notes_j[on][3] is None and lane_of(h[2]) != lane_of(notes_j[on][2]):
                        notes_j[on] = notes_j[on][:3] + (h[2],)
                elif (h[0] < t_first - 0.05 and prev_lead == k) or (h[0] > t_last + 0.05 and k == "cym" and lead == "cym"):
                    notes_j.append((h[0], h[1], h[2], None))
                elif lone and k != "cym" and not any(a_ - 0.03 < h[0] < b_ for a_, b_ in rolls_j):
                    notes_j.append((h[0], h[1], h[2], None))
        # (gap-fill candidates: the other drums' hits -- worked out over the whole song after the bars, below)
        if lead != "timb":
            for k in ("p1", "drum"):
                if k != lead:
                    FILL_CAND.extend(h for h in groups[k] if not (timp_led and h[2] == "SD"))
        if timp_led:
            TIMP_BARS.append(j)
        moments = {}
        for h in hs:
            if h[2].startswith("TIMP") or h[2] in CYM:
                continue
            key_t = next((t for t in moments if abs(t - h[0]) < 0.03), h[0])
            moments.setdefault(key_t, set()).add(h[2])
        tutti = {t: c for t, c in moments.items() if len(c) >= 3}
        own = [n for n in notes_j if n[2] != "TBi"]  # (the tambourine's fills don't count against a band chord bar)
        if lead != "timb" and own and all(any(abs(n[0] - t) < 0.03 for t in tutti) for n in own):
            for n in own:
                t = next(t for t in tutti if abs(n[0] - t) < 0.03)
                TUTTI.append((n[0], sorted({lane_of(c) for c in tutti[t]})))
            TUTTI_BARS.append(j)
        line_hits += sorted(notes_j, key=lambda n: n[0])
        prev_lead = lead

    # (the line's gaps fill, over the whole song so a bar line is no border: where the line has no note within an eighth
    # either side, another drum's hit there is charted -- drums only, never inside the line's roll or hold, never on the
    # key of the line note just before or after it -- user, Dec 15, Ride 3:08, "I'm just missing notes in this fill";
    # Ride 0:44, the cymbals filling between the toms on the same key, "completely unplayable"; Sevens 0:27 / 1:22,
    # fills on the bass drum's roll, "should have the roll here")
    line_hits.sort(key=lambda n: n[0])
    holds = [(a_, b_) for a_, b_, _, _ in line_hits if b_ - a_ > 0.3]
    added = []
    for h in sorted(FILL_CAND, key=lambda h: h[0]):
        e8 = 2 * sixteenth(h[0]) - 0.02
        if any(abs(n[0] - h[0]) < e8 for n in line_hits) or any(abs(n[0] - h[0]) < e8 for n in added):
            continue
        if any(a_ - 0.03 < h[0] < b_ + 0.03 for a_, b_ in holds):
            continue
        before = [n for n in line_hits if n[0] < h[0]]
        after = [n for n in line_hits if n[0] > h[0]]
        lk = lane_of(h[2])
        if (before and h[0] - before[-1][0] < 4 * sixteenth(h[0]) and lane_of(before[-1][2]) == lk) or \
                (after and after[0][0] - h[0] < 4 * sixteenth(h[0]) and lane_of(after[0][2]) == lk):
            continue
        added.append((h[0], h[1], h[2], None))
    # (a fill is a run: three or more hits in the same gap of the line -- a single hit there is left out, Sevens 0:29 /
    # 1:23; user, Dec 15: "this entire section is worse")
    starts = [n[0] for n in line_hits]
    import bisect as _bs
    gaps = {}
    for f in added:
        gaps.setdefault(_bs.bisect_left(starts, f[0]), []).append(f)
    added = [f for g_ in gaps.values() if len(g_) >= 3 for f in g_]
    line_hits = sorted(line_hits + added, key=lambda n: n[0])
    kept = [(a_, b_, c_) for a_, b_, c_, _ in line_hits]
    BD_DROPS = []
    home = [lane_of(c) for _, _, c in kept]
    lanes_ = list(home)
    by_code = {}
    for i, (st, en, code) in enumerate(kept):
        by_code.setdefault(code, []).append(i)
    for code, idx in by_code.items():
        if code.endswith("i"):
            continue
        run = [idx[0]]
        for a_, b_ in zip(idx, idx[1:] + [None]):
            if b_ is not None and kept[b_][0] - kept[a_][0] < STICK_GAP and kept[a_][1] - kept[a_][0] <= 0.3:
                run.append(b_)
                continue
            if len(run) > 1:
                for back, i in enumerate(reversed(run)):
                    lanes_[i] = home[i] if back % 2 == 0 else PARTNER[home[i]]
                if len(run) >= 3 and line_hits[run[0]][3] == "BD" and line_hits[run[-1]][3] == "BD":
                    line_hits[run[-1]] = tuple(line_hits[run[-1]][:3]) + (None,)
                    BD_DROPS.append(round(kept[run[-1]][0], 2))
            run = [b_] if b_ is not None else []
    rows = [list(h) + [lane] for h, lane in zip(line_hits, lanes_)]
    is_roll = [(round(r[0], 4), r[2]) in ROLLS for r in rows]
    merged, merged_roll = [], []
    i = 0
    while i < len(rows):
        j = i
        # (faster than the bar's own sixteenths too: plain sixteenths at a fast tempo aren't a roll -- user, Dec 15,
        # Ride 0:06 / 0:14, the floor tom's and timpani's sixteenths lumped into one roll; "lgtm")
        while (j + 1 < len(rows) and rows[j + 1][2] == rows[i][2] and rows[j + 1][0] - rows[j][0] < ROLL_GAP
               and rows[j + 1][0] - rows[j][0] < 0.85 * sixteenth(rows[j][0])
               and not is_roll[j] and not is_roll[j + 1]):
            j += 1
        if j - i >= 2:
            last = j - 1 if j - i >= 3 else j
            r = list(rows[i])
            r[1] = rows[last][0] + (0.04 if last < j else 0.1)
            r[4] = home[i]
            r[3] = rows[i][3]
            merged.append(r)
            merged_roll.append(True)
            i = last + 1
            continue
        merged.append(rows[i])
        merged_roll.append(is_roll[i])
        i += 1
    notes = []
    n_rolls = 0
    notes_prev = []
    CHORD_DROPS = []
    m_lanes = [r[4] for r in merged]
    # (the line's own notes either side, for the chord checks -- the tambourine's fills in between don't move chords)
    own_i = [i for i, r in enumerate(merged) if r[2] != "TBi"]
    prev_own = {own_i[k]: own_i[k - 1] for k in range(1, len(own_i))}
    next_own = {own_i[k]: own_i[k + 1] for k in range(len(own_i) - 1)}
    for mi, ((st, en, code, ch, lane), roll) in enumerate(zip(merged, merged_roll)):
        pi, ni = prev_own.get(mi), next_own.get(mi)
        # (no chord on the key of the line's note right before or right after, within an eighth -- user, Dec 15, Ride
        # 0:21: "chords where the next note or previous note repeats a chord note ... VERY difficult to follow"; "lgtm")
        eighth = 2 * sixteenth(st)
        # (unless the chord is two keys on one hand -- J then J K plays, J then D J doesn't: user, Dec 15, Sevens 2:32)
        same_hand = ch is not None and (lane < 2) == (lane_of(ch) < 2)
        if ch is not None and not same_hand and (
                (pi is not None and st - merged[pi][0] <= eighth + 0.01 and m_lanes[pi] == lane_of(ch)) or
                (ni is not None and merged[ni][0] - st <= eighth + 0.01 and m_lanes[ni] == lane_of(ch))):
            CHORD_DROPS.append(round(st, 2))
            ch = None
        # (a chord whose line note repeats the key struck a sixteenth before moves that note one key in, D to F, K to J --
        # user, Dec 18, Arabesque Percussion 2:15: "the D DJ K quick pattern is tough because of the repeated D ...
        # more playable as D FJ K")
        if ch is not None and lane in (0, 3) and pi is not None and 0 < st - merged[pi][0] <= SIXTEENTH + 0.01 \
                and m_lanes[pi] == lane and lane_of(ch) != (1 if lane == 0 else 2):
            lane = 1 if lane == 0 else 2
            m_lanes[mi] = lane
        n = {"start": round(st, 4), "end": round(max(en, st + 0.05), 4), "midi": 60 + 3 * lane, "vel": 90,
             "trill": False, "local_hint": lane, "drum": code}
        if ch is not None and lane_of(ch) != lane and not any(0 < st - p_[0] <= SIXTEENTH and p_[1] == lane_of(ch) for p_ in notes_prev[-3:] if not p_[2]):
            n["chord_lane"] = lane_of(ch)
            n["chord_drum"] = ch
        elif ch is not None and lane_of(ch) != lane:
            CHORD_DROPS.append(round(st, 2))
        tk = next((k_ for t_, k_ in TUTTI if abs(t_ - st) < 0.02), None)
        # (inside a quick run on one drum the band chord goes on its first and last notes only, and the run alternates
        # hands between them -- a chord on every sixteenth is too fast: user, Dec 18, Arabesque Percussion 2:08)
        in_run = (mi > 0 and merged[mi - 1][2] == code and st - merged[mi - 1][0] < STICK_GAP) and \
            (mi + 1 < len(merged) and merged[mi + 1][2] == code and merged[mi + 1][0] - st < STICK_GAP)
        if in_run:
            tk = None
        if tk and len(tk) >= 2:
            n.pop("chord_lane", None)
            n.pop("chord_drum", None)
            if lane not in tk:
                lane = tk[0]
                n["local_hint"] = lane
                n["midi"] = 60 + 3 * lane
            n["chord_lanes"] = [l for l in tk if l != lane]
        for e in corr.get("chords", []):
            m_ = G[int(e["measure"])]
            L_ = m_[3] * 16 / m_[4]
            if any(abs(st - (m_[1] + (m_[2] - m_[1]) * float(x) / L_)) < 0.02 for x in e["sixteenths"]):
                n.pop("chord_lane", None)
                n.pop("chord_drum", None)
                want = ["DFJK".index(c) for c in e["keys"]]
                if lane not in want:
                    lane = want[0]
                    n["local_hint"] = lane
                    n["midi"] = 60 + 3 * lane
                n["chord_lanes"] = [l for l in want if l != lane]
        notes_prev.append((st, lane, code == "TBi"))
        if roll and en - st >= ROLL_MIN:
            partner = n.pop("chord_lane", None)
            n.pop("chord_drum", None)
            n["roll_lane"] = partner if partner is not None and (partner < 2) != (lane < 2) else PARTNER[lane]
            n["keep_hold"] = True
            n_rolls += 1
        elif roll or en - st > 0.3:
            n["keep_hold"] = True
            if roll:
                n["roll_hold"] = True
        notes.append(n)

    import collections
    log("    -> percussion build: big band chord bars", TUTTI_BARS, "chord drops", CHORD_DROPS, "bass drum drops",
        BD_DROPS, "timpani-led bars", TIMP_BARS, "drums", len(notes), "rolls", n_rolls,
        dict(collections.Counter("DFJK"[n["local_hint"]] for n in notes)), {k: len(v) for k, v in mallets.items()})
    return [{"name": "Drums", "notes": notes}] + [{"name": k, "notes": sorted(v, key=lambda n: n["start"])} for k, v in mallets.items()]


def timpani_hits(notes):
    """The timpani spread by pitch over F, J, K (TIMP1-3)."""
    ms = sorted({int(n["midi"]) for n in notes})
    lo_cut = ms[len(ms) // 3] if ms else 0
    hi_cut = ms[2 * len(ms) // 3] if ms else 0
    out = []
    for n in notes:
        mm = int(n["midi"])
        lane = 1 if mm < lo_cut else 2 if mm < hi_cut else 3
        out.append((float(n["start"]), float(n["end"]), f"TIMP{lane}", bool(n.get("_roll"))))
    return out
