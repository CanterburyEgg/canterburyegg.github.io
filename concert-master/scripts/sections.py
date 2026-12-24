"""Section charts: play one section of the band (user, Dec 8: section charts are mainly the base for 2-4 player co-op,
one player per section; plan in section_charts_plan.md).

A section build lines the whole score up with the recording as usual, then hands the lead picker only the section's
parts, so every later rule (timing, holds, trills, layout) runs unchanged and the full chart is untouched.

Sections (user, Dec 8: "Upper Winds, Upper Brass, Low Winds, Percussion, Strings"; horns with Upper Brass; harp and
celesta with Percussion, organ left out). A song only offers the sections its score has parts for.
"""
import bisect
import os
import re

SECTIONS = {
    "upper-winds": "Upper Winds",
    "upper-brass": "Upper Brass",
    "low-winds": "Low Winds",
    "percussion": "Percussion",
    "strings": "Strings",
}

# (checked in this order: the first match wins, so "English horn" is a wind, not brass, and "bass clarinet" is low)
_RULES = [
    ("strings", r"violin|viola|cello|contrabass(?!oon)|double bass|^strings"),
    ("percussion", r"timpani|mallet|glock|xylo|marimba|celesta|harp|percussion|drum|cymbal|vibraphone|chimes|bells"),
    ("upper-winds", r"english horn"),
    ("upper-brass", r"horn"),
    ("low-winds", r"bass clarinet|contrabass clarinet|contra alto clarinet|string bass|bassoon|tenor sax|baritone sax|trombone|euphonium|baritone|tuba|"
                  r"^[be]b bass$|bass oboe"),
    ("upper-brass", r"trumpet|cornet|flugel"),
    ("upper-winds", r"picc|flute|oboe|clarinet|soprano sax|alto sax|sax"),
]


def section_of(part_name: str) -> str | None:
    n = (part_name or "").lower().strip()
    for sec, rx in _RULES:
        if re.search(rx, n):
            return sec
    return None  # (organ and anything unknown: in no section)


def filter_staves(staves: list[dict], section: str) -> list[dict]:
    if section not in SECTIONS:
        raise ValueError(f"unknown section '{section}' (one of {', '.join(SECTIONS)})")
    return [st for st in staves if section_of(st["name"]) == section]


def sections_for(staves: list[dict]) -> list[str]:
    have = {section_of(st["name"]) for st in staves}
    return [s for s in SECTIONS if s in have]


# Songs whose recording is a concert band transcription of the orchestral score we read (the Holst planets: the US Air
# Force Heritage of America Band plays Merlin Patterson's transcription). The band has no strings, so their lines go to
# the winds (plan agreed with the user, Dec 20; two other band transcriptions checked in strings_to_band.md):
#   violins / violas: bars no wind already plays -> Upper Winds when high (clarinets take the violins' place in a band),
#     Low Winds when low (Mars's col legno ostinato on G); bars a wind already doubles are left to that wind
#   cellos / basses -> Low Winds (both transcriptions put them on the band's bass line)
BAND_STRINGS = {"jupiter", "mars", "mercury"}
STRINGS_SPLIT = 60  # (median pitch, middle C and up = high)


def _merge_repeats(ns):
    """(a violin or viola line hammering one pitch -- six or more repeats or a tremolo -- is one long note in the band:
    Mercury 0:34.5-0:41.5, the first violins' repeated high E is the piccolo's hold; user, Dec 21: "THIS is where the
    piccolo hold should end")"""
    ns = sorted(ns, key=lambda n: float(n["start"]))
    res, i = [], 0
    while i < len(ns):
        k = i
        while k + 1 < len(ns) and int(ns[k + 1]["midi"]) == int(ns[i]["midi"]) and \
                float(ns[k + 1]["start"]) - float(ns[k]["end"]) < 0.35:
            k += 1
        if k - i + 1 >= 6:
            res.append(dict(ns[i], end=ns[k]["end"], merged=True))
        else:
            res.extend(ns[i:k + 1])
        i = k + 1
    return res


def strings_to_band(staves: list[dict], grid) -> list[dict]:
    """New wind staves carrying the string lines (for BAND_STRINGS songs), named so section_of files them."""
    winds = [n for st in staves if section_of(st["name"]) in ("upper-winds", "low-winds", "upper-brass") for n in st["notes"]]
    wind_idx = sorted((float(n["start"]), int(n["midi"])) for n in winds)
    starts = [w[0] for w in wind_idx]

    # (a wind doubles a string note only in the same octave: the second violins' tune at Mercury 0:19.9 is doubled by
    # the bassoon an octave down, which leaves the band's upper winds to play it -- user, Dec 21: "shouldn't it still be
    # on the main melody?")
    def has_wind(n):
        t, m = float(n["start"]), int(n["midi"])
        i = bisect.bisect_left(starts, t - 0.03)
        while i < len(wind_idx) and wind_idx[i][0] <= t + 0.03:
            if wind_idx[i][1] == m:
                return True
            i += 1
        return False

    bars = [(float(g[0]), float(g[1])) for g in grid] or [(0.0, 1e9)]
    out = []
    for st in staves:
        if section_of(st["name"]) != "strings":
            continue
        nm = st["name"].lower()
        abbr = "Vn2" if re.search(r"violins? (ii|2)\b", nm) else "Vn1" if "violin" in nm else \
            "Vla" if "viola" in nm else "Vc" if "cello" in nm else "Cb"
        notes = sorted(st["notes"], key=lambda x: float(x["start"]))
        if abbr not in ("Vc", "Cb"):
            notes = _merge_repeats(notes)
        up, lo = [], []
        for b0, b1 in bars:
            ns = [n for n in notes if b0 - 1e-6 <= float(n["start"]) < b1 - 1e-6]
            if not ns:
                continue
            if abbr in ("Vc", "Cb"):
                lo.extend(ns)
                continue
            if sum(1 for n in ns if has_wind(n)) >= 0.7 * len(ns):
                # (a wind already plays the bar; but the notes no wind plays still go -- a run the strings and winds
                # pass between them, Mercury 0:12.6, the violins' F-sharp A-flat A between the woodwinds' notes)
                ns = [n for n in ns if not has_wind(n)]
                if not ns:
                    continue
            med = sorted(int(n["midi"]) for n in ns)[len(ns) // 2]
            (up if med >= STRINGS_SPLIT else lo).extend(ns)
        if up:
            out.append({"name": f"Clarinet from {abbr}", "notes": up})
        if lo:
            out.append({"name": f"Bass Clarinet from {abbr}", "notes": lo})
    return out


# Drums in the Percussion chart go by instrument, each drum on its own key the whole way through (user, Dec 8: "By
# instrument: each drum gets its own key", e.g. bass drum D, snare F, cymbals J, toms or auxiliary K). The score
# reader gives each drum note's staff position (steps above the bottom line); in standard drum notation the bass drum
# sits in the bottom space, the snare in the third space, and cymbals on or above the top line.
def drum_lane(pos: int | None) -> int:
    """The key a drum sits on: bass drum D; the toms spread by pitch over the other three keys (low F, middle J, high
    K); snare F; cymbals J (user, Dec 9: "toms should also be spread by pitch, on the three keys that the bass drums
    aren't on")."""
    if pos is None:
        return 1
    if pos <= 2:
        return 0  # bass drum: D
    if pos == 5:
        return 1  # snare: F
    if pos >= 8:
        return 2  # cymbals: J
    if pos <= 4:
        return 1  # low tom: F
    if pos == 6:
        return 2  # middle tom: J
    return 3  # high tom: K


# Sticking: quick hits on one drum alternate hands, each finger with its partner on the other hand -- D with K, F with
# J (user, Dec 9: "sticking happens between HANDS, and specifically fingers per hand. DK and FJ, since that feels the
# most like alternating hits for drums")
STICK_PARTNER = {0: 3, 3: 0, 1: 2, 2: 1}
STICK_GAP = 0.2  # (hits on the same drum this close together are one run)


def drum_staff(raw_staves: list[dict]) -> dict | None:
    """The unpitched drum parts as one staff for the Percussion chart's lead picker: each note keyed to its drum
    (local_hint = key, a one-off pin) and given a stand-in pitch per key so the picker sees a line, not one note.
    Quick runs on one drum alternate between the drum's key and its partner on the other hand (STICK_PARTNER)."""
    notes = []
    for st in raw_staves:
        if not st.get("is_drum") or "timp" in st["name"].lower():
            continue
        for n in st["notes"]:
            notes.append((n, drum_lane(n.get("drum_pos"))))
    if not notes:
        return None
    notes.sort(key=lambda x: float(x[0]["start"]))
    lanes = [lane for _, lane in notes]
    # (a quick run lands on the drum's own key; the notes leading into it alternate hands backwards from there, so a
    # sixteenth into the downbeat is the one that switches -- user, Dec 9, Sevens' ride, "8 8 8 8 8 16")
    by_pos = {}
    for i, (n, _) in enumerate(notes):
        by_pos.setdefault(n.get("drum_pos"), []).append(i)
    for idx in by_pos.values():
        run = [idx[0]]
        for a, b in zip(idx, idx[1:] + [None]):
            if b is not None and float(notes[b][0]["start"]) - float(notes[a][0]["start"]) < STICK_GAP:
                run.append(b)
                continue
            if len(run) > 1:
                for back, i in enumerate(reversed(run)):
                    if back % 2 and notes[i][1] in STICK_PARTNER:
                        lanes[i] = STICK_PARTNER[notes[i][1]]
            run = [b] if b is not None else []
    out = [dict(n, midi=60 + 3 * lane, local_hint=lane) for (n, _), lane in zip(notes, lanes)]
    return {"name": "Drums", "notes": out}


def percussion_lead(lead_staves, band_staves, grid):
    """The Percussion chart is the rhythm section with the occasional bells lick (user, Dec 9: "HEAVILY favor drums",
    "I want you to mostly feel like the rhythm section, with occasional bells licks"; "Timpani counts as drums";
    "Mallets can play whatever they have as long as the drums are resting"). Bar by bar:
      - the drums (the drum kit; the timpani where the kit rests);
      - the mallets where the drums rest;
      - the mallets where they play a tune nobody else in the band has (3+ notes on 3+ different pitches -- a repeated
        note is a rhythm, not a tune -- under a third of them doubled, while the band plays);
      - a quick mallet flourish (4+ notes, 0.15s apart or less, stepping one way) where the drums play at most two
        hits under it -- spliced in, the drums either side.
    Returns the lead notes (score seconds) and the per-bar report."""
    drums = [st for st in lead_staves if st["name"] == "Drums"]
    timp = [st for st in lead_staves if "timp" in st["name"].lower()]
    mallets = [st for st in lead_staves if st not in drums and st not in timp]
    bounds = [(float(a) - 0.02, float(b) - 0.02) for a, b in grid]

    def in_bar(sts, a, b):
        return sorted((dict(n, staff=st["name"]) for st in sts for n in st["notes"] if a <= float(n["start"]) < b),
                      key=lambda n: float(n["start"]))

    band_starts = sorted(float(n["start"]) for st in band_staves for n in st["notes"])

    band_keys = set()
    for st in band_staves:
        for n in st["notes"]:
            band_keys.add((round(float(n["start"]) * 20), int(n["midi"]) % 12))

    def doubled(n):
        k = round(float(n["start"]) * 20)
        return any((k + d, int(n["midi"]) % 12) in band_keys for d in (-1, 0, 1))

    band_count = {}
    for st in band_staves:
        for n in st["notes"]:
            kk = (round(float(n["start"]) * 20), int(n["midi"]) % 12)
            band_count.setdefault(kk, set()).add(st["name"])

    def doubled_by_band(n):
        # (two or more band parts on it: one part alongside the mallets isn't the band's rip -- Sevens 2:22.1)
        k = round(float(n["start"]) * 20)
        who = set()
        for d in (-1, 0, 1):
            who |= band_count.get((k + d, int(n["midi"]) % 12), set())
        return len(who) >= 2

    def flourishes(ns):
        out, i = [], 0
        while i < len(ns):
            j = i
            while j + 1 < len(ns) and float(ns[j + 1]["start"]) - float(ns[j]["start"]) <= 0.15 and \
                    0 < abs(int(ns[j + 1]["midi"]) - int(ns[j]["midi"])) <= 4 and \
                    (j == i or (int(ns[j + 1]["midi"]) - int(ns[j]["midi"])) * (int(ns[j]["midi"]) - int(ns[j - 1]["midi"])) > 0):
                j += 1
            if j - i + 1 >= 4:
                out.append(ns[i:j + 1])
            i = j + 1
        return out

    lead, report = [], []
    bars_ = []
    prev_m = None
    for a, b in bounds:
        dr = in_bar(drums, a, b) or in_bar(timp, a, b)
        ml = in_bar(mallets, a, b)
        # (one mallet instrument per bar, the one with the most notes -- the last bar's on a tie -- so the bells,
        # xylophone and chimes don't pile up on each other: Sevens 2:10, "YIKES")
        if ml:
            cnt, pitches = {}, {}
            for n in ml:
                cnt[n["staff"]] = cnt.get(n["staff"], 0) + 1
                pitches.setdefault(n["staff"], set()).add(int(n["midi"]))
            # (a moving line beats a one-note pulse -- Sevens 2:11-2:15, the xylophone's figure over the bells' F's)
            pick = max(cnt, key=lambda k: (len(pitches[k]) > 1, cnt[k], k == prev_m))
            ml = [n for n in ml if n["staff"] == pick]
            prev_m = pick
        what = "drums" if dr else "rest"
        # (a bar where only the timpani play under the mallets' line: the mallets -- what's heard there is the bells, not
        # the timpani's held notes: user, Dec 18, Arabesque Percussion 5:05, "I can hop to the bells here, the hold isn't
        # a roll so it's meaningless"; 3:41, "this hold on K and the following notes don't match anything I'm hearing")
        timp_only = bool(dr) and all(str(n.get("drum", "")).startswith("TIMP") or n.get("staff", "") in [t["name"] for t in timp] for n in dr)
        if timp_only and ml and len(ml) >= 3 and len({int(n["midi"]) for n in ml}) >= 2:
            dr = []
        if not dr and ml:
            notes, what = ml, "mallets (drums resting)"
        elif len(dr) <= 1 and len(ml) >= 3 and len({int(n["midi"]) for n in ml}) >= 2 and \
                not any(float(n["end"]) - float(n["start"]) >= 0.3 or n.get("roll_lane") is not None or n.get("keep_hold")
                        for n in dr):
            # (not when that one hit is a roll or a hold that fills the bar: Sevens 0:28 / 1:22 / 2:26, "should have the
            # roll here", "the hold was better than the bell fill")
            # (a bar where the drums strike once at most and the mallets play a line: the mallets -- user, Dec 15,
            # Ride 1:47, a lone ride bell under the bells' line: "what's this one F"; "LGTM")
            notes, what = ml, "mallets (drums resting)"
        elif ml and len(ml) >= 3 and len({int(n["midi"]) for n in ml}) >= 3 and sum(1 for n in ml if doubled(n)) < len(ml) / 3 and \
                bisect.bisect_left(band_starts, b) - bisect.bisect_left(band_starts, a) >= 3:
            # (only while the band plays: in a percussion break nothing is doubled, and the drums lead it)
            notes, what = ml, "mallets (their own tune)"
        else:
            notes = list(dr)
            for fl in flourishes(ml):
                # (only a flourish of the mallets' own: most of its notes not doubled by the band -- a band-wide rip
                # with the mallets on it isn't a mallet lick; user, Dec 15: "are these mallet flourishes doubling an
                # existing part?", "let's do that flourish rule")
                if os.environ.get("CM_FL_DEBUG"):
                    print("    [flourish]", round(float(fl[0]["start"]), 2), [int(n["midi"]) for n in fl],
                          [sorted({q for d in (-1, 0, 1) for q in band_count.get((round(float(n["start"]) * 20) + d, int(n["midi"]) % 12), set())}) for n in fl])
                t0, t1 = float(fl[0]["start"]), float(fl[-1]["end"])
                under = [n for n in notes if t0 - 0.02 <= float(n["start"]) <= t1]
                # (but a doubled flourish still plays where the drums have nothing at all -- the alternative is no notes:
                # user, Dec 15, Sevens 2:17: "removing this flourish leaves the chart empty")
                before = [n for n in under if float(n["start"]) < float(fl[-1]["start"]) - 0.02]  # (a hit on its landing doesn't count)
                if before and sum(1 for n in fl if doubled_by_band(n)) >= len(fl) / 2:
                    continue
                if len(under) <= 2:
                    notes = [n for n in notes if n not in under] + fl
                    what = "drums + mallet flourish"
            notes.sort(key=lambda n: float(n["start"]))
        bars_.append([dr, ml, notes, what])
    # (the mallets' own tune holds its stretch: one or two drum bars between bars of it stay with the mallets, if they
    # play there; a lone bar of it among drum bars goes back to the drums -- user, Dec 15, Ride 1:23: "it should be more
    # consistent about when it does and doesn't fill"; "the drum hits in this section are pretty important")
    TUNE = "mallets (their own tune)"
    W = [r[3] for r in bars_]
    i = 1
    while i < len(bars_):
        if W[i] != TUNE and W[i - 1] == TUNE:
            j = i
            while j < len(bars_) and W[j] != TUNE:
                j += 1
            if j < len(bars_) and j - i <= 2 and all(len(bars_[k][1]) >= 3 for k in range(i, j)):
                for k in range(i, j):
                    bars_[k][2], bars_[k][3] = list(bars_[k][1]), TUNE + ", holding its stretch"
            i = j
        i += 1
    W = [r[3] for r in bars_]
    # (once the drums take back over for longer than the bells can hold -- three bars or more -- the bells' tune doesn't
    # come straight back: a stretch of it starting within four bars of the last one stays with the drums, where they
    # play a figure -- user, Dec 15, Ride 1:20: "once it becomes drums for a longer period, it should stay drums")
    last_end, i = None, 0
    while i < len(bars_):
        if W[i].startswith(TUNE):
            j = i
            while j < len(bars_) and W[j].startswith(TUNE):
                j += 1
            if last_end is not None and 3 <= i - last_end <= 4 and all(len(bars_[k][0]) >= 3 for k in range(i, j)):
                for k in range(i, j):
                    bars_[k][2], bars_[k][3] = list(bars_[k][0]), "drums (they took over)"
            else:
                last_end = j
            i = j
        else:
            i += 1
    W = [r[3] for r in bars_]
    for i in range(1, len(bars_) - 1):
        if W[i] == TUNE and not W[i - 1].startswith(TUNE) and not W[i + 1].startswith(TUNE) and len(bars_[i][0]) >= 3:
            bars_[i][2], bars_[i][3] = list(bars_[i][0]), "drums (bells' lone bar)"
    # (in a mallet bar, a lone drum hit -- no other drum within 0.3s -- takes over its moment from the mallets: the drum
    # interjections are part of the line -- user, Dec 15, Ride 1:21: "Can we have the one-note interjects supercede the
    # bell part on just that note?")
    line_starts = sorted(float(m["start"]) for r in bars_ for m in r[2])
    for r in bars_:
        dr, ml, notes, what = r
        if not what.startswith("mallets") or not dr:
            continue
        lone = [n for n in dr if not any(o is not n and abs(float(o["start"]) - float(n["start"])) < 0.3 for o in dr)]
        # (but not a lone cymbal or ride bell tap inside a quick bells figure -- a line note other than the one it
        # replaces within 0.12s, either side, this bar or the next: user, Dec 15, Ride 1:44, the ride bell's F
        # jackhammering the bells' F: "This line looks awful now")
        def crowds(n):
            s = float(n["start"])
            k = bisect.bisect_left(line_starts, s - 0.12)
            return any(0.06 <= abs(x - s) < 0.12 for x in line_starts[k:k + 8])
        lone = [n for n in lone if not (n.get("drum") in ("RC", "CC", "GG") and n.get("chord_drum") in (None, "RC", "CC", "GG")
                                        and crowds(n))]
        if os.environ.get("CM_FL_DEBUG"):
            for n in lone:
                print("    [interject]", round(float(n["start"]), 2), n.get("drum"), n.get("chord_drum"))
        if lone:
            keep = [n for n in notes if not any(abs(float(n["start"]) - float(d["start"])) < 0.06 for d in lone)]
            r[2] = sorted(keep + lone, key=lambda n: float(n["start"]))
            r[3] = what + " + drum interjections"
    for dr, ml, notes, what in bars_:
        lead += notes
        report.append(what)
    return lead, report


# How a section chart is built (user, Dec 8):
#   1. "for each section, if there's an instrument playing the melodic line, take that. do that through the piece."
#      Wherever one of the section's parts plays the full chart's tune (same notes, any octave), the section plays it;
#      elsewhere it plays its own most prominent line (the lead picker on its parts alone).
#   2. "for each section, if there are parts doubled, see if one instrument has an available harmony or countermelody
#      line. If only one section does, take that. If BOTH sections do, weigh which one is more interesting." Where two
#      sections both play the tune, each looks for a part playing something else (a harmony is fine here: the other
#      section stays on the tune -- "I'm happy with alto line IF another section is already on the melody"). Only one
#      has one: that section takes it. Both do: the one whose line is more interesting takes it; a near tie goes to
#      the decoupling rule, then to whoever didn't have the tune just before ("yyyyyes" to interest first). But
#      continuity comes before all of that: within 3s of the pair's last split, the same section stays off the tune
#      if it can ("we do have to favor continuity section over section").
#   3. "favor runs in the high woodwinds": runs count extra toward an Upper Winds line's interest (only ever where
#      the tune is doubled: "only when the tune is doubled").
#   4. "favor decoupling high woodwinds from trumpets/horns, which often dominate unison sections": on a near tie
#      between Upper Winds and Upper Brass, Upper Winds is the one that leaves the tune ("E) yes").
# Every section's build makes the same decisions (they're worked out from all sections at once), so the charts agree.

def _key(n):
    return round(float(n["start"]) * 20)


def _index(notes):
    idx = {}
    for n in notes:
        idx.setdefault(_key(n), []).append(n)
    return idx


def _find(idx, n):
    for d in (0, -1, 1):
        for m in idx.get(_key(n) + d, ()):
            if int(m["midi"]) % 12 == int(n["midi"]) % 12:
                return m
    return None


def interest(notes, section):
    """How interesting a line is to play: distinct notes, melodic movement, rhythmic variety, not just held notes; and
    for Upper Winds, runs (4+ quick notes stepping one way)."""
    if len(notes) < 2:
        return 0.0
    notes = sorted(notes, key=lambda n: float(n["start"]))
    mids = [int(n["midi"]) for n in notes]
    durs = [float(n["end"]) - float(n["start"]) for n in notes]
    distinct = len(set(mids))
    moving = sum(1 for a, b in zip(mids, mids[1:]) if a != b) / (len(mids) - 1)
    rhythms = len({round(d * 8) for d in durs})
    held = sum(1 for d in durs if d >= 0.5) / len(durs)
    runs = 0
    k = 0
    while k < len(notes) - 3:
        j = k
        while (j + 1 < len(notes) and float(notes[j + 1]["start"]) - float(notes[j]["start"]) < 0.2
               and 0 < abs(mids[j + 1] - mids[j]) <= 3
               and (j == k or (mids[j + 1] - mids[j]) * (mids[j] - mids[j - 1]) > 0)):
            j += 1
        if j - k >= 3:
            runs += 1
            k = j
        else:
            k += 1
    score = distinct + 3.0 * moving + rhythms - 2.0 * held
    if section == "upper-winds":
        score += 2.5 * runs
    return score


def share_tunes(section, staves, score_dur, score_path, lead, conduct_fn):
    if section == "percussion":
        return lead, []

    def conduct(sts):
        out = conduct_fn(sts, score_dur, score_path)
        if len(sts) == 1:
            out = [dict(n, staff=sts[0]["name"]) for n in out]  # (one staff comes back unlabelled)
        return out

    full_lead = conduct(staves)
    secs = [x for x in SECTIONS if x != "percussion" and any(section_of(st["name"]) == x for st in staves)]
    parts = {x: [st for st in staves if section_of(st["name"]) == x] for x in secs}

    # 1. each section's line: its own lead, with the full chart's tune wherever one of its parts plays it
    on_tune = {}
    lines = {}
    for x in secs:
        base = lead if x == section else conduct(parts[x])
        idxs = [(st["name"], _index(st["notes"])) for st in parts[x]]
        flags, tune_notes, prefer = [], [], None
        for fn in full_lead:
            hit = None
            for name, idx in sorted(idxs, key=lambda q: q[0] != prefer):
                m = _find(idx, fn)
                if m is not None:
                    hit = dict(m, staff=name)
                    prefer = name
                    break
            flags.append(hit)
        # (stretches of 3+ tune notes, gaps under 1s; up to 2 tune notes the section's part skips inside a stretch are
        # rests, not a hop to another part for one note -- Sevens 0:05.4, the soprano sax's tied E-flat)
        runs, cur, miss = [], [], 0
        for fn, h in zip(full_lead, flags):
            if h is not None and (not cur or float(fn["start"]) - float(cur[-1][0]["start"]) < 1.0):
                cur.append((fn, h))
                miss = 0
            elif h is None and cur and miss < 2 and float(fn["start"]) - float(cur[-1][0]["start"]) < 0.6:
                miss += 1
            else:
                if len(cur) >= 3:
                    runs.append(cur)
                cur = [(fn, h)] if h is not None else []
                miss = 0
        if len(cur) >= 3:
            runs.append(cur)
        keep = set()
        out = list(base)
        for r in runs:
            s0, s1 = float(r[0][1]["start"]), float(r[-1][1]["start"])
            out = [n for n in out if not (s0 - 0.05 <= float(n["start"]) <= s1 + 0.05)] + [h for _, h in r]
            keep.update(id(fn) for fn, _ in r)
        out.sort(key=lambda n: float(n["start"]))
        lines[x] = out
        on_tune[x] = [id(fn) in keep for fn in full_lead]

    # 2-4. where two sections both play the tune, one may take a harmony / countermelody instead
    def alternative(x, s0, s1, tune_idx):
        best = None
        for st in parts[x]:
            seg = [n for n in st["notes"] if s0 - 0.05 <= float(n["start"]) <= s1 + 0.05]
            if len(seg) < 2 or sum(1 for n in seg if _find(tune_idx, n) is not None) >= 0.5 * len(seg):
                continue
            sc = interest(seg, x)
            if best is None or sc > best[0]:
                best = (sc, st["name"], seg)
        return best

    report = []
    times = [float(fn["start"]) for fn in full_lead]
    full_sec = [section_of(fn.get("staff", "")) for fn in full_lead]
    decisions = []
    for a_i, a in enumerate(secs):
        for b in secs[a_i + 1:]:
            both = [p and q for p, q in zip(on_tune[a], on_tune[b])]
            spans, cur = [], []
            for k, f in enumerate(both):
                if f and (not cur or times[k] - times[cur[-1]] < 1.0):
                    cur.append(k)
                else:
                    if len(cur) >= 4:
                        spans.append(cur)
                    cur = [k] if f else []
            if len(cur) >= 4:
                spans.append(cur)
            # A new line entering partway through a doubled stretch (a part that was resting comes in with something
            # else) wins it: both sections stay on the tune until it enters, then its section moves to it, and the
            # other keeps the tune the whole way (user, Dec 8: "the horns counter-melody is critical to have ... parts
            # can be doubled if one section breaks to a new line partway through the segment" -- Sevens 0:00-0:18,
            # soprano sax and flugelhorn together until the horns come in at 0:05.7).
            segs, cur_seg = [], []
            for sp in spans:
                if cur_seg and times[sp[0]] - times[cur_seg[-1][-1]] < 3.0:
                    cur_seg.append(sp)
                else:
                    if cur_seg:
                        segs.append(cur_seg)
                    cur_seg = [sp]
            if cur_seg:
                segs.append(cur_seg)
            handled = set()
            for seg in segs:
                g0, g1 = times[seg[0][0]], times[seg[-1][-1]]
                tune_idx = _index([full_lead[k] for sp in seg for k in sp])
                best = None
                for x in (a, b):
                    for st in parts[x]:
                        ns_ = sorted(st["notes"], key=lambda n: float(n["start"]))
                        entry = next((float(n["start"]) for n in ns_ if g0 + 0.5 < float(n["start"]) <= g1), None)
                        if entry is None or any(entry - 1.5 <= float(n["start"]) < entry for n in ns_):
                            continue  # (not an entrance: it was already playing)
                        line = [n for n in ns_ if entry - 0.01 <= float(n["start"]) <= g1 + 0.05]
                        if len(line) < 3 or sum(1 for n in line if _find(tune_idx, n) is not None) >= 0.5 * len(line):
                            continue
                        sc = interest(line, x)
                        if best is None or (entry, -sc) < (best[0], -best[1]):
                            best = (entry, sc, x, st["name"], line)
                if best is None:
                    continue
                entry, sc, mover, name, line = best
                decisions.append((entry, g1, mover, b if mover == a else a, (sc, name, line)))
                handled.update(id(sp) for sp in seg)
            last = None  # (end, mover) of this pair's previous split
            for sp in spans:
                if id(sp) in handled:
                    continue
                s0, s1 = times[sp[0]], times[sp[-1]]
                tune_idx = _index([full_lead[k] for k in sp])
                alt_a, alt_b = alternative(a, s0, s1, tune_idx), alternative(b, s0, s1, tune_idx)
                if not alt_a and not alt_b:
                    continue
                if last and s0 - last[0] < 3.0 and (alt_a if last[1] == a else alt_b):
                    # (continuity first: right after a split, the section that left the tune stays off it, rather than
                    # the two swapping -- user, Dec 8: "the jump down from the alto harmony to the main melody is SUPER
                    # awkward ... we do have to favor continuity section over section")
                    mover = last[1]
                elif alt_a and not alt_b:
                    mover = a
                elif alt_b and not alt_a:
                    mover = b
                elif abs(alt_a[0] - alt_b[0]) > 0.1 * max(alt_a[0], alt_b[0], 1e-6):
                    mover = a if alt_a[0] > alt_b[0] else b
                elif {a, b} == {"upper-winds", "upper-brass"}:
                    mover = "upper-winds"
                else:
                    # (near tie: whoever didn't carry the tune in the 4s before moves)
                    before = [full_sec[k] for k in range(len(times)) if s0 - 4.0 <= times[k] < s0 - 0.05]
                    mover = a if before.count(a) < before.count(b) else b
                alt = alt_a if mover == a else alt_b
                decisions.append((s0, s1, mover, b if mover == a else a, alt))
                last = (s1, mover)
    # (somebody always keeps the tune: a move is dropped if the section meant to keep the tune is itself moving off
    # it over the same stretch -- decided in a fixed order, so every section's build agrees)
    moving = []
    for s0, s1, mover, keeper, alt in sorted(decisions, key=lambda d: (d[0], SECTIONS_ORDER.index(d[2]))):
        if any(m == keeper and not (e < s0 or s > s1) for s, e, m in moving):
            continue
        moving.append((s0, s1, mover))
        if mover != section:
            continue
        # (only where the keeper really is on the tune: a section never leaves the tune where it's the only one on it)
        kept = [times[k] for k in range(len(times)) if s0 - 0.05 <= times[k] <= s1 + 0.05 and on_tune[keeper][k]]
        if not kept:
            continue
        def covered(t, kept=kept):
            i = bisect.bisect_left(kept, t - 0.6)
            return i < len(kept) and kept[i] <= t + 0.6
        lines[section] = sorted(
            [n for n in lines[section] if not (s0 - 0.05 <= float(n["start"]) <= s1 + 0.05 and covered(float(n["start"])))]
            + [dict(n, staff=alt[1]) for n in alt[2] if covered(float(n["start"]))],
            key=lambda n: float(n["start"]),
        )
        report.append((s0, s1, keeper, f"plays {alt[1]} (interest {alt[0]:.1f})"))
    return lines[section], report


def snap_to_tune(section, sec_staves, lead, tune, grid, song_band=False):
    """Where the full chart's line is this section's alone -- most of a bar's tune notes played by this section's parts
    and hardly any by another section's -- and the section is already on it with holes, it fills the holes (user, Dec 21, Mercury Upper
    Winds: "if the chart matches the main line in the full chart, and no other instrument is playing that part, the
    chart snaps to that part"). Catches lines the parts pass between them inside a bar (a run split between flutes,
    clarinets and violins) that the bar-by-bar part pick can't follow. Percussion doubling (celesta, harp) doesn't count
    as another section. Returns (lead, bars snapped)."""
    if section == "percussion" or not tune or os.environ.get("CM_NO_TUNE_SNAP"):
        return lead, []
    idx = {}
    for st in sec_staves:
        sec = section_of(st["name"])
        if sec in (None, "percussion", "strings"):
            continue
        for n in st["notes"]:
            idx.setdefault(round(float(n["start"]) * 50), set()).add((int(n["midi"]) % 12, sec))

    def owners(n):
        k = round(float(n["start"]) * 50)
        pc = int(n["midi"]) % 12
        return {s for d in (-1, 0, 1) for (q, s) in idx.get(k + d, ()) if q == pc}
    snapped = []
    out = list(lead)
    for j, g in enumerate(grid):
        a, b = float(g[0]) - 0.02, float(g[1]) - 0.02
        tn = [n for n in tune if a <= float(n["start"]) < b]
        if len(tn) < 3:
            continue
        ow = [owners(n) for n in tn]
        mine = sum(1 for o in ow if section in o)
        theirs = sum(1 for o in ow if o and section not in o)  # (another section's alone; doubling it doesn't take it away)
        cur = [n for n in out if a <= float(n["start"]) < b]
        tk0 = {(round(float(n["start"]) * 50) + d, int(n["midi"]) % 12) for n in tn for d in (-1, 0, 1)}
        on0 = sum(1 for n in cur if (round(float(n["start"]) * 50), int(n["midi"]) % 12) in tk0)
        # (somebody always plays the tune: in a band transcription, where the full chart's line is this section's
        # instruments' alone and the section is on another line, it takes the tune -- user, Dec 21, Mercury Upper Winds
        # 0:14-0:21, the violins' high tune: "SOMEONE should be playing the tune at all times. In this case it's the upper
        # winds")
        if song_band and mine >= 0.8 * len(tn) and theirs == 0 and on0 < 0.5 * max(1, len(cur)):
            out = [n for n in out if not (a <= float(n["start"]) < b)] + [dict(n, snapped=True) for n in tn]
            snapped.append(j + 1)
            continue
        if os.environ.get("CM_SNAP_DEBUG"):
            cur0 = [n for n in out if a <= float(n["start"]) < b]
            print(f"    [snap] m.{j+1} tune {len(tn)} mine {mine} theirs {theirs} cur {len(cur0)}")
        if mine < 0.6 * len(tn) or theirs > 0.2 * len(tn):
            continue
        cur = [n for n in out if a <= float(n["start"]) < b]
        sig = lambda ns: sorted((round(float(n["start"]) * 50), int(n["midi"])) for n in ns)  # noqa: E731
        if sig(cur) == sig(tn):
            continue
        # (only where the section is already on that line -- most of its notes in the bar are the line's -- and has holes
        # in it: "if the chart matches the main line")
        tk = {(round(float(n["start"]) * 50) + d, int(n["midi"]) % 12) for n in tn for d in (-1, 0, 1)}
        on = sum(1 for n in cur if (round(float(n["start"]) * 50), int(n["midi"]) % 12) in tk)
        if not cur or on < 0.7 * len(cur) or len(cur) >= len(tn):
            continue
        # (the holes only: the line's notes between the section's first and last in the bar -- not a stray note from the
        # phrase before; Mercury Upper Brass 0:59.2, Arabesque Upper Brass 5:31.8)
        t0, t1 = min(float(n["start"]) for n in cur) - 0.01, max(float(n["start"]) for n in cur) + 0.01
        # (a run that carries on into the next bar: its holes at the bar's end count too -- the section's next note
        # comes right after the bar line)
        nxt = next((float(n["start"]) for n in out if float(n["start"]) >= b), None)
        if nxt is not None and nxt - b < 0.5 * (b - a):
            t1 = b
        have = {(round(float(n["start"]) * 50) + d, int(n["midi"]) % 12) for n in cur for d in (-1, 0, 1)}
        fill = [dict(n, snapped=True) for n in tn if t0 < float(n["start"]) < t1
                and (round(float(n["start"]) * 50), int(n["midi"]) % 12) not in have]
        # (two notes or more: a run's missing stretch, not one stray note -- Arabesque Upper Winds 1:27.2 stays as locked)
        if len(fill) < 2:
            continue
        out = out + fill
        snapped.append(j + 1)
    out.sort(key=lambda n: float(n["start"]))
    return out, snapped


SECTIONS_ORDER = list(SECTIONS)


# A song's section plan, by ear (user, Dec 8: "for Sevens, let me just give you the exact 'who plays what when'"):
# scripts/<song>_sections.txt. Where a section has a plan, the plan decides its line and the tune-sharing rules
# don't run for it. Format:
#   [upper-winds]
#   1-16: soprano          (measures 1 to 16 inclusive: the part whose name holds every word, e.g. "soprano")
#   17: alto
#   18.3-20: flugel 1      (a measure.beat start or end: from beat 3 of m.18)
#   21-24: rest            (nothing)
#   25-27: tune            (the full chart's line: a band transcription giving another section's tune to this one --
#                           Mercury 0:26, user, Dec 21: "this back-and-forth pattern is in the trumpets")
#   28: flute 1            (a part from another section works too, when no part of this one matches)
#   # comments
# Measures not listed keep what the rules give.
def load_plan(stem: str):
    from pathlib import Path
    f = Path(__file__).resolve().parent / f"{stem.lower()}_sections.txt"
    if not f.exists():
        return {}
    plan, cur = {}, None
    for raw in f.read_text(encoding="utf-8").splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line:
            continue
        if line.startswith("[") and line.endswith("]"):
            cur = line[1:-1].strip()
            plan.setdefault(cur, [])
            continue
        rng, part = (x.strip() for x in line.split(":", 1))
        a, _, b = rng.partition("-")
        plan[cur].append((a.strip(), (b or a).strip(), part.lower()))
    return plan


def _pos_to_sec(pos: str, grid, end=False):
    m, _, beat = pos.partition(".")
    m = int(m)
    s0, s1, num, den = grid[min(m, len(grid)) - 1]
    if not beat:
        return s1 if end else s0
    return s0 + (s1 - s0) * (float(beat) - 1) / max(1, num)


def apply_plan(section, stem, staves, lead, tune=None):
    """Returns (lead, applied?) -- the section's planned parts replacing its lead measure by measure."""
    import meter_grid
    entries = load_plan(stem).get(section)
    if not entries:
        return lead, False
    grid = meter_grid.grid()
    mine = [st for st in staves if section_of(st["name"]) == section or (section == "percussion" and st["name"] == "Drums")]
    for a, b, part in entries:
        s0 = _pos_to_sec(a, grid) - 0.02
        s1 = _pos_to_sec(b, grid, end="." not in b) - 0.02
        lead = [n for n in lead if not (s0 <= float(n["start"]) < s1)]
        if part == "rest":
            continue
        if part == "tune":
            if tune is None:
                raise SystemExit("section plan: 'tune' needs the full chart's line")
            lead += [dict(n, by_ear=True) for n in tune if s0 <= float(n["start"]) < s1]
            continue
        words = part.split()
        # ("... every other": every other note of the part, from the first -- a band arranger thinning a woodwind run
        # for the brass; Mercury 3:01, user, Dec 21: "the trumpets are playing solo eighth notes there, or every other
        # note in the pattern")
        alternate = words[-2:] == ["every", "other"]
        if alternate:
            words = words[:-2]
        # ("... hold": the part's first note in the span, held to the span's end -- a band piccolo holding one note
        # where the orchestra's line breaks it up or drops an octave; Mercury 0:32.3-0:46.5, user, Dec 21: "the piccolo
        # should hold the same note all the way through here")
        hold = words[-1] == "hold"
        if hold:
            words = words[:-1]
        # (a part named exactly wins over one that merely contains the words: "clarinet from vla" is the violas' high
        # bars, not "Bass Clarinet from Vla" -- Mercury Low Winds 1:06, user, Dec 23: "this really sounds like the
        # bassoons to me")
        src = next((st for st in mine + list(staves) if st["name"].lower() == " ".join(words)), None) or \
            next((st for st in mine if all(w in st["name"].lower() for w in words)), None) or \
            next((st for st in staves if all(w in st["name"].lower() for w in words)), None)
        if src is None:
            raise SystemExit(f"section plan: no {section} part matching '{part}' (parts: {', '.join(st['name'] for st in mine)})")
        picked = [n for n in src["notes"] if s0 <= float(n["start"]) < s1]
        if hold and picked:
            picked = [dict(picked[0], end=s1 - 0.05, plan_hold=True)]
        lead += [dict(n, staff=src["name"] + (" (held)" if hold else ""), by_ear=True) for n in (picked[::2] if alternate else picked)]
    lead.sort(key=lambda n: float(n["start"]))
    return lead, True


# ---------------------------------------------------------------------------------------------------------------------
# Building a section from its parts (user, Dec 8: "take each part and generate its track, then merge them ... you'll
# clearly see what's overlapping, what's harmony underneath a consistent line, and what's a true countermelody; we
# won't miss out on any solos or part handoffs"). Each part is read measure by measure and given a role (melody,
# countermelody, held line, harmony, accompaniment, rest); each section then follows its most important line, part by
# part, with the tune-sharing rules between sections on top:
#   - melody first: any part on the melody wins, even a lone one under everyone else's harmony (Sevens m.17: "only the
#     Bb Clarinet is playing the melody and every other instrument is playing harmony -> follow the melody");
#   - a lone part's figure that another section plays too, while the rest of this section rests, is that other
#     section's: rest (Sevens m.26: "the Alto Sax plays notes in the climb but the ENTIRE rest of the section rests
#     for one measure AND that part is mirrored in the horns: the woodwinds should rest there");
#   - where two sections both have the melody: the doubled-tune rules (continuity, an entering line, only one with
#     another line, interest, Upper Winds leaving on a tie with Upper Brass, never everyone off the tune).
ROLE_RANK = {"melody": 5, "counter": 4, "held": 3, "harmony": 2, "accomp": 1, "rest": 0}


def measure_role(notes, tune, tune_onsets):
    if not notes:
        return "rest"
    k = lambda t: round(float(t) * 20)  # noqa: E731
    on_tune = sum(1 for n in notes if any((k(n["start"]) + d, int(n["midi"]) % 12) in tune for d in (-1, 0, 1)))
    # (and it has to cover the tune: most of the measure's tune notes -- a held note that happens to match one tune
    # note isn't the melody; Sevens m.11-18, the horns' long notes)
    covered = sum(1 for (tk, pc) in tune if any(k(n["start"]) - tk in (-1, 0, 1) and int(n["midi"]) % 12 == pc for n in notes))
    if tune and on_tune >= 0.6 * len(notes) and covered >= 0.5 * len(tune):
        return "melody"
    mids = [int(n["midi"]) for n in notes]
    # (a rip -- the whole measure one quick run of three or more notes stepping the same way -- is a moving figure, even
    # in the tune's rhythm: user, Dec 9, Sevens 3:27: "the instrument I ACTUALLY hear on the rip here is the horns")
    srt = sorted(notes, key=lambda n: float(n["start"]))
    sm = [int(n["midi"]) for n in srt]
    if len(srt) >= 3 and all(float(b["start"]) - float(a["start"]) <= 0.15 for a, b in zip(srt, srt[1:])) and \
            all(0 < abs(b - a) <= 3 for a, b in zip(sm, sm[1:])) and len({(b > a) for a, b in zip(sm, sm[1:])}) == 1:
        return "counter"
    # (moving in the tune's own rhythm is a harmony, repeated notes or not -- user, Dec 9, Sevens 3:05: the flutes and
    # clarinets doubling the trumpets' F F F, then a third above on G G G, are still the line, not an accompaniment)
    same_rhythm = sum(1 for n in notes if any(k(n["start"]) + d in tune_onsets for d in (-1, 0, 1)))
    if tune_onsets and same_rhythm >= 0.7 * len(notes) and len(notes) >= 3 and \
            sum(1 for t in tune_onsets if any(k(n["start"]) - t in (-1, 0, 1) for n in notes)) >= 0.7 * len(tune_onsets):
        return "harmony"
    repeats = sum(1 for a, b in zip(mids, mids[1:]) if a == b) / max(1, len(mids) - 1)
    if len(notes) >= 3 and (repeats >= 0.6 or len(set(mids)) <= 2):
        return "accomp"
    if tune_onsets and same_rhythm >= 0.7 * len(notes) and len(notes) >= 3:
        return "harmony"
    if len(notes) <= 2:
        return "held"
    return "counter"


def build_from_parts(section, sec_staves, tune_lead, grid, overrides=None, landings=None):
    """Returns the section's lead notes (score seconds), or None for sections this doesn't handle."""
    if section == "percussion":
        return None, []
    secs = [x for x in SECTIONS if x != "percussion" and any(section_of(st["name"]) == x for st in sec_staves)]
    parts = {x: [st for st in sec_staves if section_of(st["name"]) == x] for x in secs}
    M = len(grid)
    bounds = [(float(a) - 0.02, float(b) - 0.02) for a, b in grid]  # (grid: each measure's (start, end), score s)
    tune_by_m = []
    for a, b in bounds:
        tn = [n for n in tune_lead if a <= float(n["start"]) < b]
        tune_by_m.append(({(round(float(n["start"]) * 20), int(n["midi"]) % 12) for n in tn}, {round(float(n["start"]) * 20) for n in tn}))
    # per part, per measure: notes and role
    info = {}
    raw_info = {}  # (each part's own notes, before the misread fix below takes the majority's)
    for x in secs:
        for st in parts[x]:
            ns = sorted(st["notes"], key=lambda n: float(n["start"]))
            starts = [float(n["start"]) for n in ns]
            per = []
            for j, (a, b) in enumerate(bounds):
                seg = ns[bisect.bisect_left(starts, a):bisect.bisect_left(starts, b)]
                per.append((seg, measure_role([n for n in seg if not n.get("is_grace")], *tune_by_m[j])))
            info[st["name"]] = per
            raw_info[st["name"]] = [list(seg) for seg, _ in per]

    # (OMR slips: where parts double each other -- the same rhythm, mostly the same notes -- a part that disagrees
    # with the others takes the majority's notes in its own octave; user, Dec 9, Sevens 1:18: Flute 1's repeated F's
    # read as held notes while every other part doubling it plays F F F F G F E-flat)
    def sig(seg):
        return tuple(sorted((round(float(n["start"]) * 20), int(n["midi"]) % 12) for n in seg if not n.get("is_grace")))
    # (within a section: another section's figure isn't a misreading -- user, Dec 11, Ride Upper Brass 2:34, m.133: the
    # horns' held G took the woodwinds' G A-flat G E-flat C walk down, "I don't see any of the brass instruments that
    # play the three-note walkdown")
    for j in range(M):
      for xs in [None]:
        groups = {}
        for x in secs:
            for st in parts[x]:
                seg = info[st["name"]][j][0]
                if len(seg) >= 3:
                    groups.setdefault(sig(seg), []).append(st["name"])
        for key, members in list(groups.items()):
            # (only toward the biggest group, and only a bigger one than the part's own: Sevens m.54, piccolo and Flute
            # 1 misread the same way while oboe and two clarinets agree -- the three win; user, Dec 9: "I think I'm
            # still missing notes here")
            if len(members) < 2 or len(members) < max(len(v) for v in groups.values()):
                continue
            for x in secs:
                for st in parts[x]:
                    p = st["name"]
                    seg = info[p][j][0]
                    own = groups.get(sig(seg), [])
                    if p in members or len(seg) < 2 or len(own) >= len(members):
                        continue
                    # (from another section's parts only if the part has three notes or more of its own: a couple of
                    # long notes under a moving line is its own part, not a misreading -- user, Dec 11, Ride Upper Brass
                    # 2:34, m.133: the horns' held G took the woodwinds' walk down, "I don't see any of the brass
                    # instruments that play the three-note walkdown")
                    # (nor where the other section's extra notes all fall inside a long note of the part's own: a held
                    # note under a moving figure -- the trumpets' G A-flat G-held against the woodwinds' G A-flat G E-flat
                    # C. Two parts misread the same way are still corrected: Sevens Low Winds' last bars; user, Dec 11:
                    # "I think we had a double-misread in a different part in Sevens")
                    mine = set(sig(seg))
                    if not any(section_of(m) == x for m in members):
                        if len(seg) < 3:
                            continue
                        src0 = info[members[0]][j][0]
                        extra = [n for n in src0 if not n.get("is_grace") and
                                 (round(float(n["start"]) * 20), int(n["midi"]) % 12) not in mine]
                        if extra and all(any(float(m_["start"]) + 0.01 < float(n["start"]) < float(m_["end"]) - 0.01
                                             and float(m_["end"]) - float(m_["start"]) >= 0.3 for m_ in seg) for n in extra):
                            continue
                    mine = set(sig(seg))
                    if len(mine & set(key)) >= 0.6 * min(len(mine), len(key)) and len(mine ^ set(key)) <= 3:
                        src = info[members[0]][j][0]
                        mid_mine = sorted(int(n["midi"]) for n in seg)[len(seg) // 2]
                        mid_src = sorted(int(n["midi"]) for n in src)[len(src) // 2]
                        shift = 12 * round((mid_mine - mid_src) / 12)
                        fixed = [dict(n, midi=int(n["midi"]) + shift) for n in src]
                        info[p][j] = (fixed, measure_role(fixed, *tune_by_m[j]))

    # 1. each section's choice per measure: its best role, the part that played it last measure if it still can
    choice = {x: [None] * M for x in secs}  # (part name, role)
    for x in secs:
        prev = None
        last_mid = None
        for j in range(M):
            cands = [(info[st["name"]][j][1], st["name"]) for st in parts[x]]
            best = max((ROLE_RANK[r] for r, _ in cands), default=0)
            if best == 0:
                choice[x][j] = (None, "rest")
                continue
            top = [p for r, p in cands if ROLE_RANK[r] == best]
            prev_r = next((r for r, p in cands if p == prev), "rest")
            if prev in top:
                pick = prev
            elif prev and best < ROLE_RANK["melody"] and ROLE_RANK[prev_r] >= ROLE_RANK["harmony"] and not (
                    # (but a moving figure beats a held note: Sevens m.69, the trumpets' answer in a call and answer
                    # while the horns hold; user, Dec 9, 1:49: "the call and answer are appropriately split")
                    prev_r == "held" and best >= ROLE_RANK["counter"] and max(
                        len(info[p][j][0]) for r, p in cands if ROLE_RANK[r] == best) >= 4
                    # (unless the held notes are the tune's own: Sevens m.119, the tune itself holds)
                    and not (tune_by_m[j][0] and sum(1 for (tk, pc) in tune_by_m[j][0] if any(
                        round(float(n["start"]) * 20) - tk in (-1, 0, 1) and int(n["midi"]) % 12 == pc
                        for n in info[prev][j][0])) >= 0.5 * len(tune_by_m[j][0]))):
                # (no melody to take: stay on the line being played rather than hop parts every measure)
                pick = prev
            else:
                # (among parts doubling the same line, the one nearest the register being played, so a hand-over
                # isn't an octave jump; piccolo only when nothing else plays it -- user, Dec 9, Sevens 0:15: the
                # piccolo-to-clarinet hand-over dropped two octaves and reshuffled the keys)
                def reg(p):
                    mids = [int(n["midi"]) for n in info[p][j][0]]
                    return sorted(mids)[len(mids) // 2] if mids else 60
                ref = last_mid if last_mid is not None else 74
                # (but first the part playing the most of the tune: Sevens m.66, three clarinets and the altos all
                # end the bar on the tune's F G A-flat, but only Clarinet 1 plays its G F first; user, Dec 9, 1:38:
                # "can you check the D D Dh here to confirm the notes are actually repeated")
                def cov(p):
                    tn = tune_by_m[j][0]
                    return sum(1 for (tk, pc) in tn if any(round(float(n["start"]) * 20) - tk in (-1, 0, 1) and int(n["midi"]) % 12 == pc
                                                           for n in info[p][j][0]))
                pick = min(top, key=lambda p: (-cov(p) if best == ROLE_RANK["melody"] else 0, abs(reg(p) - ref) // 6,
                                               "piccolo" in p.lower(), -interest(info[p][j][0], x)))
            choice[x][j] = (pick, [r for r, p in cands if p == pick][0])
            prev = pick
            mids = [int(n["midi"]) for n in info[pick][j][0]]
            if mids:
                last_mid = sorted(mids)[len(mids) // 2]

    # (no one- or two-measure detours: if the same part is chosen on both sides of a short stretch and plays through
    # it, it keeps going -- a measure the analysis reads as a held note or a harmony is still the same line)
    for x in secs:
        for width in (1, 2):
            for j in range(1, M - width):
                p0, p1 = choice[x][j - 1][0], choice[x][j + width][0]
                if p0 and p0 == p1 and any(choice[x][k][0] != p0 for k in range(j, j + width)) and all(
                        info[p0][k][1] != "rest" for k in range(j, j + width)) and not any(
                        # (but never over the melody arriving where that part doesn't have it: Sevens m.112, the flutes
                        # and clarinets enter on the tune while the altos hold a note)
                        choice[x][k][1] == "melody" and info[p0][k][1] != "melody" for k in range(j, j + width)) and not any(
                        # (nor over a moving figure where that part only holds: Sevens m.69, the trumpets' answer under
                        # the horns' long note)
                        choice[x][k][1] == "counter" and info[p0][k][1] == "held" for k in range(j, j + width)):
                    for k in range(j, j + width):
                        r = info[p0][k][1]
                        choice[x][k] = (p0, "melody" if choice[x][j - 1][1] == "melody" and choice[x][j + width][1] == "melody" else r)

    # (Low Winds follows the bass line: the lowest line its bass instruments play -- usually just bass, sometimes a
    # real low figure; a held bass note gives way to a moving low figure; where the bass instruments rest, an
    # accompaniment (a pedal, off-beat chords) rests with them. User, Dec 9, Sevens Low Winds: "Follow the bass line by
    # default: seems good. I want to make sure we really capture the coolest thing the bass line is doing, which is
    # USUALLY just playing bass but sometimes a real low figure" / 3:32 "BOY can I not hear that part myself")
    BASS_WORDS = ("tuba", "string bass", "contra", "trombone 3", "baritone sax")
    if "low-winds" in secs:
        x = "low-winds"
        bass = [st["name"] for st in parts[x] if any(w in st["name"].lower() for w in BASS_WORDS)]

        def med(p, j):
            ms = sorted(int(n["midi"]) for n in info[p][j][0] if not n.get("is_grace"))
            return ms[len(ms) // 2] if ms else 999
        prev = None
        for j in range(M):
            playing = [p for p in bass if info[p][j][1] != "rest"]
            # (the bass part being followed still holds its note into this bar, with no new note of its own, and the
            # others only strike that same note again: it's still one held note -- Sevens Low Winds 0:17, the tuba's
            # re-strike at the bar line; a re-strike the part itself writes stays, 0:58)
            if prev and info[prev][j - 1][0] and playing and info[prev][j][1] == "rest":
                last = max(info[prev][j - 1][0], key=lambda n: float(n["end"]))
                if float(last["end"]) > bounds[j][0] + 0.1 and all(
                        [int(n["midi"]) % 12 for n in info[p][j][0] if not n.get("is_grace")] == [int(last["midi"]) % 12]
                        for p in playing):
                    choice[x][j] = (prev, "held")
                    info[prev][j] = ([], "held")
                    continue
            if not playing:
                if choice[x][j][1] == "accomp":
                    choice[x][j] = (None, "rest")
                prev = None
                continue
            lo = min(med(p, j) for p in playing)
            # (the bass line: the line most of the playing bass instruments share, in any octave; else the lowest)
            def sig(p):
                # (a re-strike of the same note counts as one held note: a breath, or a tie the scan misread -- Sevens Low
                # Winds 0:17, the tuba's and contra's B struck twice under the string bass's one; user, Dec 9: "why does
                # this D double-hit?")
                out, last = [], None
                for n in sorted((n for n in info[p][j][0] if not n.get("is_grace")), key=lambda n: float(n["start"])):
                    if last is not None and int(n["midi"]) == int(last["midi"]) and float(n["start"]) - float(last["end"]) < 0.08:
                        last = n
                        continue
                    out.append((round(float(n["start"]) * 20), int(n["midi"]) % 12))
                    last = n
                return tuple(out)
            groups = {}
            for p in playing:
                groups.setdefault(sig(p), []).append(p)
            line = max(groups.values(), key=lambda g: (len(g), -min(med(p, j) for p in g)))
            fewest = min(len(info[p][j][0]) for p in line)
            clean = [p for p in line if len(info[p][j][0]) == fewest]
            # (and of those, the one whose notes ring longest -- a held note across the bar line stays one note)
            pick = prev if prev in clean else min(clean, key=lambda p: (med(p, j), -max(float(n["end"]) for n in info[p][j][0])))
            if info[pick][j][1] in ("held", "accomp"):
                movers = [st["name"] for st in parts[x] if info[st["name"]][j][1] in ("counter", "melody")
                          and med(st["name"], j) <= lo + 12 and len(info[st["name"]][j][0]) >= 3]
                if movers:
                    pick = min(movers, key=lambda p: med(p, j))
            choice[x][j] = (pick, info[pick][j][1])
            prev = pick

    import os as _os
    _dbg = _os.environ.get("CM_SECTION_DEBUG")

    def dump(tag):
        if _dbg:
            for x in secs:
                print(f"[{tag}] {x:12s} " + " ".join(f"{j+1}:{(c[0] or '-')[:6]}/{c[1][:3]}" for j, c in enumerate(choice[x]) if int(_os.environ.get("CM_SECTION_DEBUG_FROM", "0")) <= j < int(_os.environ.get("CM_SECTION_DEBUG_FROM", "0")) + 40))

    dump("pick")
    if _dbg and _os.environ.get("CM_SECTION_DEBUG_ROLES"):
        lo, hi = (int(v) for v in _os.environ["CM_SECTION_DEBUG_ROLES"].split("-"))
        for x in secs:
            for st in parts[x]:
                p = st["name"]
                print(f"[role] {p[:16]:16s} " + " ".join(f"{j+1}:{info[p][j][1][:3]}{len(info[p][j][0])}" for j in range(lo - 1, min(hi, M))))
    if _dbg and _os.environ.get("CM_SECTION_DEBUG_NOTES"):
        for jm in (int(v) for v in _os.environ["CM_SECTION_DEBUG_NOTES"].split(",")):
            j = jm - 1
            print(f"[notes] m.{jm} tune: " + " ".join(f"{tk/20:.2f}/{pc}" for tk, pc in sorted(tune_by_m[j][0])))
            for x in secs:
                for st in parts[x]:
                    p = st["name"]
                    print(f"[notes] m.{jm} {p[:16]:16s} " + " ".join(f"{float(n['start']):.2f}/{int(n['midi'])%12}{'g' if n.get('is_grace') else ''}" for n in info[p][j][0]))

    def alt_part(x, js):
        """This section's best line other than the melody over measures js: (score, part) or None."""
        best = None
        for st in parts[x]:
            p = st["name"]
            # (a real countermelody only -- not held notes or an accompaniment; user, Dec 9: 0:33's oboe held notes and
            # 0:53's repeated E-flats weren't worth leaving the melody for)
            # (and continuous: most of the stretch, not bursts -- user, Dec 9, Sevens 3:05: the flute doubling the
            # trumpet is the line, not the altos' fragments)
            playing = [j for j in js if info[p][j][1] == "counter"]
            # (and more than a one-measure blip: Sevens m.115, a three-note figure pulled the woodwinds off the
            # flutes-and-clarinets tune for a bar; user, Dec 9: "flipping between melody/countermelody a lot")
            if len(playing) < 2:
                continue
            # (a countermelody may mix moving bars and long notes -- the horns' sweeping line at Sevens 3:12 -- as long
            # as it never turns into an accompaniment or a harmony mimicking the tune; user, Dec 9: "countermelodies are
            # important ... sweeping counter-parts while NOT having the harmony lines that mostly mimic the melody")
            line = [j for j in js if info[p][j][1] in ("counter", "held")]
            span = js
            if len(playing) < max(1, 0.75 * len(js)) and not (len(line) >= 0.75 * len(js) and len(playing) >= len(js) / 3):
                # (or a sustained stretch of such a line inside a longer doubled passage, four bars or more: Sevens
                # 3:05-3:24, the horns turn from the tune to their countermelody at m.112)
                runs, cur = [], []
                for j in js:
                    if info[p][j][1] in ("counter", "held"):
                        cur.append(j)
                    else:
                        if cur:
                            runs.append(cur)
                        cur = []
                if cur:
                    runs.append(cur)
                runs = [r for r in runs if len(r) >= 4 and sum(1 for j in r if info[p][j][1] == "counter") >= max(2, len(r) / 3)]
                if not runs:
                    continue
                span = max(runs, key=len)
            notes = [n for j in span for n in info[p][j][0]]
            sc = interest(notes, x) + sum(ROLE_RANK[info[p][j][1]] for j in span) / len(span)
            if best is None or sc > best[0]:
                best = (sc, p, span)
        return best

    def line_share(x, p, js):
        """The share of section x's parts playing part p's line (the same notes, any octave) over measures js."""
        def sigs(q, j):
            return {(round(float(n["start"]) * 20), int(n["midi"]) % 12) for n in info[q][j][0] if not n.get("is_grace")}
        n_on = 0
        for st in parts[x]:
            q = st["name"]
            hits = sum(1 for j in js if sigs(p, j) and len(sigs(q, j) & sigs(p, j)) >= 0.7 * len(sigs(p, j)))
            if hits >= 0.5 * len(js):
                n_on += 1
        return n_on / max(1, len(parts[x]))

    # 2. the melody shared between sections
    # (a harmony moving with the tune counts as doubling it: Sevens 3:05-3:24, the woodwinds' F F F G G G bars)
    on_tune_r = lambda c: c[1] in ("melody", "harmony")  # noqa: E731

    def holds_tune(c, j):
        # (a held measure of the tune itself, e.g. Sevens m.119)
        return c[0] and c[1] == "held" and tune_by_m[j][0] and sum(1 for (tk, pc) in tune_by_m[j][0] if any(
            round(float(n["start"]) * 20) - tk in (-1, 0, 1) and int(n["midi"]) % 12 == pc for n in info[c[0]][j][0])) >= 0.5 * len(tune_by_m[j][0])
    moved = {x: [False] * M for x in secs}
    for ai, a in enumerate(secs):
        for b in secs[ai + 1:]:
            both = [(on_tune_r(choice[a][j]) or holds_tune(choice[a][j], j)) and (on_tune_r(choice[b][j]) or holds_tune(choice[b][j], j))
                    and ("melody" in (choice[a][j][1], choice[b][j][1]) or holds_tune(choice[a][j], j) or holds_tune(choice[b][j], j))
                    for j in range(M)]
            segs, j = [], 0
            while j < M:
                if both[j]:
                    k = j
                    while k + 1 < M and both[k + 1]:
                        k += 1
                    segs.append(list(range(j, k + 1)))
                    j = k + 1
                else:
                    j += 1
            last = None
            for js in segs:
                if any(moved[a][j] or moved[b][j] for j in js):
                    continue  # (one already off the tune here)
                # an entering line: a part (of either) that starts a non-melody line partway through, after resting
                entry = None
                for x in (a, b):
                    for st in parts[x]:
                        p = st["name"]
                        for j in js[1:]:
                            # (a held line counts only outside Upper Winds: the horns' long notes at Sevens 0:05 are
                            # a vivid countermelody; the altos under the horns aren't the woodwinds' line)
                            if (info[p][j][1] == "counter" or (info[p][j][1] == "held" and x != "upper-winds")) \
                                    and info[p][j - 1][1] == "rest":
                                # (a real line, carried through the rest of the stretch -- not fragments: Sevens 3:05,
                                # the altos' bits under the flutes and trumpets)
                                rest_js = [k for k in js if k >= j]
                                carried = sum(1 for k in rest_js if info[p][k][1] in ("counter", "held"))
                                if carried >= 0.75 * len(rest_js) and (entry is None or j < entry[0]):
                                    entry = (j, x, p)
                                break
                if entry:
                    j0, mover, p = entry
                    span = [j for j in js if j >= j0]
                else:
                    alt_a, alt_b = alt_part(a, js), alt_part(b, js)
                    if not alt_a and not alt_b:
                        continue
                    span = js
                    if last and js[0] - last[0] <= 2 and (alt_a if last[1] == a else alt_b):
                        mover = last[1]
                    elif alt_a and not alt_b:
                        mover = a
                    elif alt_b and not alt_a:
                        mover = b
                    elif abs(line_share(a, alt_a[1], alt_a[2]) - line_share(b, alt_b[1], alt_b[2])) >= 0.1:
                        # (both have it: it's the line of the section with more of its parts on it -- Sevens 3:12,
                        # both horns parts and Trumpet 3 against the altos, oboe and piccolo; "the horn part gets that")
                        mover = a if line_share(a, alt_a[1], alt_a[2]) > line_share(b, alt_b[1], alt_b[2]) else b
                    elif abs(alt_a[0] - alt_b[0]) > 0.1 * max(alt_a[0], alt_b[0], 1e-6):
                        mover = a if alt_a[0] > alt_b[0] else b
                    elif {a, b} == {"upper-winds", "upper-brass"}:
                        mover = "upper-winds"
                    else:
                        mover = b
                    p, span = (alt_a if mover == a else alt_b)[1:3]
                for j in span:
                    # (only while that line is a line: where it turns to accompaniment or rests, back to the melody)
                    if info[p][j][1] in ("counter", "held", "harmony"):
                        choice[mover][j] = (p, info[p][j][1])
                        moved[mover][j] = True
                last = (span[-1], mover)

    # (nobody drops the tune: where moving one section off it leaves no section on it -- the one that stayed was only
    # doubling it for part of the stretch -- that one takes a part of its own playing the tune there; user, Dec 10,
    # Ride 0:50 m.40-41: the horns' held line took Upper Brass off the trumpets' tune while Upper Winds' clarinet had
    # left it for a held G-flat, "what line am I following that plays J J J")
    for j in range(M):
        if not tune_by_m[j][0] or not any(moved[x][j] for x in secs):
            continue
        if any(choice[x][j][0] and (choice[x][j][1] == "melody" or holds_tune(choice[x][j], j)) for x in secs):
            continue
        for x in secs:
            if moved[x][j]:
                continue
            cands = [st["name"] for st in parts[x] if info[st["name"]][j][1] == "melody"]
            if cands:
                prev = choice[x][j - 1][0] if j > 0 else None
                q = prev if prev in cands else max(cands, key=lambda q: len(info[q][j][0]))
                choice[x][j] = (q, "melody")
                break

    dump("share")
    # (a flourish or countermelody finishes before the section rejoins the melody: while the part it was following
    # keeps playing into the next measure, the section stays with it to the figure's end -- user, Dec 9, Sevens 0:45:
    # the woodwinds' flourish ends on a trill in m.35; "flourishes finish before rejoining the melody")
    for x in secs:
        for j in range(M - 1):
            p, r = choice[x][j]
            if not p or r != "counter":
                continue
            nxt = info[p][j + 1]
            if nxt[1] == "rest" or choice[x][j + 1][0] == p:
                continue
            if x == "low-winds" and choice[x][j + 1][0] and any(w in choice[x][j + 1][0].lower() for w in BASS_WORDS):
                continue  # (the bass line coming in wins: Sevens Low Winds 1:52, the low figure after the tenor's rip)
            seg = [n for n in nxt[0] if not n.get("is_grace")]
            ends_held = seg and float(seg[-1]["end"]) - float(seg[-1]["start"]) >= 0.4
            rests_after = j + 2 >= M or info[p][j + 2][1] == "rest"
            # (but not when all the figure has left is one long note and the section has a moving line of its own
            # there: Mercury Upper Winds 0:19.9, m.22, oboe 1's counterline ends on a long E while clarinet 1's
            # eighth-note figure carries on; user, Dec 21: "what is the argument for the places where it's empty?")
            nc = choice[x][j + 1]
            if not _os.environ.get("CM_NO_CARRY_ON") and nxt[1] == "held" and nc[0] and nc[1] in ("counter", "melody") \
                    and len([n for n in info[nc[0]][j + 1][0] if not n.get("is_grace")]) >= 4:
                continue
            if ends_held or rests_after:
                choice[x][j + 1] = (p, nxt[1])
    # 3. a lone part's figure, mirrored in another section, while the rest of this section rests: rest
    def pcs_onsets(notes):
        return {(round(float(n["start"]) * 20), int(n["midi"]) % 12) for n in notes}
    for x in secs:
        for j in range(M):
            # (held notes aren't playing the figure: Sevens m.71, the piccolo doubles the trumpets' answer while the
            # other woodwinds hold an F; user, Dec 9, 1:49: "in a call and answer section, the call and answer are
            # appropriately split if they're played across multiple charts")
            # (and a figure moves: a part playing two long notes in the same rhythm as the held ones isn't one -- user,
            # Dec 10, Ride 1:21 m.68: the oboes' B-flat C after the sax solo, "in the regular chart it's D S D")
            playing = [st["name"] for st in parts[x] if info[st["name"]][j][1] not in ("rest", "held")
                       and sum(1 for n in info[st["name"]][j][0] if not n.get("is_grace")) >= 3]
            holding = [st["name"] for st in parts[x] if info[st["name"]][j][1] == "held"]
            if not playing or len(playing) > max(2, 0.3 * len(parts[x])) or len(parts[x]) < 3:
                continue
            # (only the woodwinds give a figure up: brass carries over whatever doubles it -- user, Dec 9, Sevens 2:33
            # the trumpet scream, and 1:38 the horns' lick)
            if not all(any(w in q.lower() for w in ("flute", "piccolo", "oboe", "clarinet", "sax", "bassoon")) for q in playing):
                continue
            if choice[x][j][0] not in playing:
                continue  # (the section isn't on that figure anyway)
            mine = set()
            for p in playing:
                mine |= pcs_onsets(info[p][j][0])
            for y in secs:
                if y == x:
                    continue
                # (but the brass never gives a figure up to woodwinds doubling it: a lone trumpet carries over them --
                # user, Dec 9, Sevens 2:33: "I hear a trumpet scream hold at the K here")
                if x == "upper-brass" and y == "upper-winds":
                    continue
                # (only if that section's own line plays the figure there -- else nobody would: user, Dec 10, Ride 0:50,
                # the trumpets' tune while Upper Brass held the horns' line, "what line am I following that plays J J J")
                py = choice[y][j][0]
                if not py or len(pcs_onsets(info[py][j][0]) & mine) < 0.5 * len(pcs_onsets(info[py][j][0]) or {0}):
                    continue
                theirs, their_n = set(), 0
                for st in parts[y]:
                    o = pcs_onsets(info[st["name"]][j][0])
                    # (woodwinds down in the brass's octave don't take a figure from the brass: they can't be heard
                    # over it, see step 6 -- Sevens 1:40, the horns keep the lick the low clarinets and altos double)
                    if y == "upper-winds" and o:
                        ms = sorted(int(n["midi"]) for n in info[st["name"]][j][0])
                        if ms[len(ms) // 2] < 72:
                            continue
                    if o & mine:
                        their_n += 1
                    theirs |= o
                # (it's theirs if more of their section plays it: Sevens m.26, both horns parts vs the two altos of
                # nine woodwinds; the horns' own held line at m.5 stays theirs)
                if mine and len(mine & theirs) >= 0.7 * len(mine) and their_n / len(parts[y]) > len(playing) / len(parts[x]):
                    # (where the rest of the section holds a note, it holds it with them -- what you hear from it)
                    if len(holding) > len(playing):
                        prev_p = choice[x][j - 1][0] if j else None
                        hp = prev_p if prev_p in holding else holding[0]
                        choice[x][j] = (hp, "held")
                    else:
                        choice[x][j] = (None, "rest")
                    break

    dump("s3")
    # 4. an interjection between the tune's phrases goes to one section: where a section's own line pauses for a
    # measure or two and it would fill the gap with a part shadowing another section's tune figure, it rests --
    # user, Dec 9, Sevens 0:52: "for interjections like this, I want only one section to play it, even if both
    # technically have the notes for it" (Flute 2 and the oboe play the walkdown on the tune's notes; Trumpet 3 has it
    # a third below while Trumpets 1 and 2 rest)
    def onsets(notes):
        return {round(float(n["start"]) * 20) for n in notes if not n.get("is_grace")}
    for x in secs:
        for j in range(1, M - 1):
            p, r = choice[x][j]
            q = choice[x][j - 1][0]
            if not p or not q or p == q or r == "melody" or info[q][j][1] != "rest":
                continue
            if not any(k < M and choice[x][k][0] == q for k in (j + 1, j + 2)):
                continue
            mo = onsets(info[p][j][0])
            for y in secs:
                py, ry = choice[y][j]
                if y == x or not py or ry != "melody":
                    continue
                oy = onsets(info[py][j][0])
                if mo and len({o for o in mo if any(o + d in oy for d in (-1, 0, 1))}) >= 0.7 * len(mo):
                    choice[x][j] = (None, "rest")
                    break

    dump("s4")
    # 5. Upper Winds takes a run most of the woodwinds play, for that measure, while another section keeps the tune --
    # user, Dec 9, Sevens 1:03: "I hear a run here in the woodwinds?" (seven of nine parts climb C E-flat F C E-flat F
    # A-flat B-flat over the trumpets' held F-G); the early rule: favour runs in the high woodwinds
    if "upper-winds" in secs:
        x = "upper-winds"
        for j in range(M):
            if choice[x][j][1] != "melody":
                continue
            if not any(y != x and choice[y][j][1] == "melody" for y in secs):
                continue
            runners = []
            for st in parts[x]:
                ns = [n for n in info[st["name"]][j][0] if not n.get("is_grace")]
                if info[st["name"]][j][1] == "counter" and len(ns) >= 6:
                    gaps = sorted(float(b["start"]) - float(a["start"]) for a, b in zip(ns, ns[1:]))
                    if gaps[len(gaps) // 2] <= 0.15:
                        runners.append(st["name"])
            if len(runners) > 0.5 * len(parts[x]):
                pick = min(runners, key=lambda p: ("piccolo" in p.lower(), -max(int(n["midi"]) for n in info[p][j][0])))
                choice[x][j] = (pick, "counter")

    dump("s5")
    lone_dropped = set()
    # (Low Winds only for now: Upper Winds and Upper Brass were approved with their lone held notes -- Sevens Upper
    # Brass 0:28 / 1:23 -- and are locked)
    LONE_SECTIONS = ("low-winds",)
    # 7. a lone note: one part plays one or two notes in a bar that the rest of its section rests through, with rests
    # either side -- dropped (the scan's misreads and cue notes; user, Dec 9, Sevens Low Winds 0:22 / 0:33: "I'd much
    # rather patch them IN then OUT, especially since there's real margin for error on the reader")
    for x in secs:
        if x not in LONE_SECTIONS:
            continue
        for j in range(M):
            p = choice[x][j][0]
            if not p:
                continue
            playing = [st["name"] for st in parts[x] if info[st["name"]][j][1] != "rest"]
            ns_ = [n for n in info[p][j][0] if not n.get("is_grace")]
            # (a lone pickup into the part's next bar counts too: Sevens Low Winds 0:33, the string bass alone a beat
            # ahead of everyone)
            # (but a note stepping straight into the part's next note is a pickup, and stays: Sevens Low Winds 0:12, the
            # tenor sax's A-flat into its held B-flat; user, Dec 9: "I actually hear a pickup note to the F here")
            nxt_n = next((n for jj in (j, j + 1) if jj < M for n in sorted(info[p][jj][0], key=lambda n: float(n["start"]))
                          if not n.get("is_grace") and float(n["start"]) > float(ns_[-1]["start"]) + 0.01), None) if ns_ else None
            pickup_step = nxt_n is not None and abs(float(nxt_n["start"]) - float(ns_[-1]["end"])) < 0.05 and \
                0 < abs(int(nxt_n["midi"]) - int(ns_[-1]["midi"])) <= 2
            if playing == [p] and len(ns_) <= 2 and not pickup_step and (j == 0 or info[p][j - 1][1] == "rest"):
                choice[x][j] = (None, "rest")
                lone_dropped.add((x, j))

    # (by-ear part choices, <song>.<section>_corrections.json 'parts': [{measures: "a-b", part, why}] -- e.g. Sevens Low
    # Winds m.39-40, the held B the user hears rather than the bass line's B B-flat)
    for m0, m1, part in overrides or []:
        if part in info:
            for j in range(max(0, m0 - 1), min(M, m1)):
                p0 = choice[section][j][0]
                # (the part's own notes, as written: the misread fix may have given it the majority's)
                own = list(raw_info[part][j])
                # (and the line it replaces comes back once the chosen part's notes end in the last bar -- Sevens Low
                # Winds m.40: the held B, then the bass line's F pickup at 0:57 is still the bass line's)
                if j == min(M, m1) - 1 and p0 and p0 != part and own:
                    t_end = max(float(n["end"]) for n in own)
                    own += [n for n in info[p0][j][0] if float(n["start"]) >= t_end - 0.02]
                info[part][j] = (own, info[part][j][1])
                choice[section][j] = (part, info[part][j][1])

    # 6. woodwinds down in the brass's octave, doubling what another chart already plays, note for note in the same
    # octave, can't be heard: Upper Winds takes a woodwind part with the line in another octave if there is one, else
    # drops out -- user, Dec 9, Sevens 1:40: the clarinets and altos double the horns' lick at F4, "drop out if the
    # woodwind part is doubled by another chart, already playing that part, IN THE SAME OCTAVE ... this is most
    # important for high woodwinds when they drop to lower octaves, so I don't count high licks that are mirrored by
    # high trumpet"
    LOW_WW = 72  # (below the C above middle C)
    fired_rest = set()
    if "upper-winds" in secs:
        x = "upper-winds"

        def keyset(q, j, octave=True):
            return {(round(float(n["start"]) * 20), int(n["midi"]) if octave else int(n["midi"]) % 12)
                    for n in info[q][j][0] if not n.get("is_grace")}

        def near(a, b):
            return sum(1 for (t, m) in a if any((t + d, m) in b for d in (-1, 0, 1)))
        fired = []
        for j in range(M):
            p, r = choice[x][j]
            if not p:
                continue
            mids = sorted(int(n["midi"]) for n in info[p][j][0] if not n.get("is_grace"))
            if len(mids) < 2 or mids[len(mids) // 2] >= LOW_WW:
                continue
            mine = keyset(p, j)
            doubled = False
            for y in secs:
                py = choice[y][j][0]
                if y != x and py and near(mine, keyset(py, j)) >= 0.7 * len(mine):
                    doubled = True
            if not doubled:
                continue
            n_ww = sum(1 for st in parts[x] if mine and near(mine, keyset(st["name"], j)) >= 0.7 * len(mine))
            n_ot = sum(1 for y in secs if y != x for st in parts[y]
                       if mine and near(mine, keyset(st["name"], j)) >= 0.7 * len(mine))
            # (but the tune stays where several woodwinds carry it and only one part elsewhere doubles it: one trumpet
            # can't cover the woodwind section -- user, Dec 11, Ride Upper Winds 2:26, the oboes, clarinet and saxes'
            # G B-flat over Trumpet 3 alone, "are these really the only notes the WWs play?"; Sevens 1:40's horns,
            # both horn parts on the lick, still take it)
            if r == "melody" and n_ww >= 2 and n_ot <= 1:
                continue
            mine_pc = keyset(p, j, False)
            other = []
            for st in parts[x]:
                q = st["name"]
                if q == p or info[q][j][1] == "rest":
                    continue
                qs = keyset(q, j)
                if near(keyset(q, j, False), mine_pc) >= 0.7 * len(mine_pc) and near(qs, mine) < 0.3 * len(mine):
                    other.append(q)
            if not other:
                # (else a high woodwind moving in the same rhythm, its own notes -- user, Dec 11, Ride Upper Winds 2:51:
                # the flutes' rip A-flat B-flat C D a fourth above the saxes' E-flat F G A-flat, "do the WWs really only
                # play this the second time?")
                mine_on = {t for (t, _) in mine}
                for st in parts[x]:
                    q = st["name"]
                    if q == p or info[q][j][1] == "rest":
                        continue
                    qn = [n for n in info[q][j][0] if not n.get("is_grace")]
                    qm = sorted(int(n["midi"]) for n in qn)
                    q_on = {round(float(n["start"]) * 20) for n in qn}
                    hit = sum(1 for t in mine_on if any(t + d in q_on for d in (-1, 0, 1)))
                    if qm and qm[len(qm) // 2] >= LOW_WW and len(q_on) >= 2 and hit >= 0.7 * len(mine_on) and \
                            len(q_on) <= len(mine_on) + 1:
                        other.append(q)
            if other:
                q = max(other, key=lambda q: sorted(int(n["midi"]) for n in info[q][j][0])[len(info[q][j][0]) // 2])
                choice[x][j] = (q, info[q][j][1])
                fired.append(f"m.{j+1}->{q}")
            else:
                choice[x][j] = (None, "rest")
                fired.append(f"m.{j+1}->rest")
                fired_rest.add(j)
        if fired:
            print("    -> low woodwinds doubling another chart in its octave: " + ", ".join(fired))

    dump("s6")
    # 7. a figure the trumpets and the woodwinds both play belongs to the brass when the woodwinds have long notes or
    # the tune to play instead -- user, Dec 11, Ride Upper Winds 2:20-2:22 (m.121-122), the C C C C figure in the
    # flutes and the trumpets over the oboes' held F and their pickup into the tune: "yes [play the long notes] if the
    # brass is playing the CCCCGF (I hear it in the trumpet), no if it's completely dropped by any chart"
    if "upper-winds" in secs and "upper-brass" in secs:
        X, Y = "upper-winds", "upper-brass"

        def pco(notes):
            return {(round(float(n["start"]) * 20), int(n["midi"]) % 12) for n in notes if not n.get("is_grace")}

        def same_fig(a, b):
            return a and b and sum(1 for (t, m) in a if any((t + d, m) in b for d in (-1, 0, 1))) >= 0.7 * max(len(a), len(b))
        fired7 = []
        for j in range(M):
            figs = {}
            for st in parts[Y]:
                q = st["name"]
                o = pco(info[q][j][0])
                # (a figure of its own: off the tune's rhythm, not a harmony moving with it)
                on_tune = sum(1 for (t, _) in o if any(t + d in tune_by_m[j][1] for d in (-1, 0, 1)))
                if "trumpet" in q.lower() and len(o) >= 4 and info[q][j][1] in ("accomp", "counter") and \
                        on_tune <= 0.34 * len(o):
                    w = [st2["name"] for st2 in parts[X] if same_fig(o, pco(info[st2["name"]][j][0]))]
                    if len(w) >= 2:
                        figs[q] = (o, w)
            if not figs:
                continue
            q, (o, _) = next(iter(figs.items()))
            px, py = choice[X][j][0], choice[Y][j][0]
            ox = pco(info[px][j][0]) if px else set()
            oy = pco(info[py][j][0]) if py else set()
            a0, a1 = bounds[j]
            if same_fig(o, ox) and same_fig(o, oy):
                # (both charts on the figure: the woodwinds hold the long note that rings through the bar instead)
                held = [st["name"] for st in parts[X] if j > 0 and any(
                    float(n["start"]) < a0 - 0.01 and float(n["end"]) >= a0 + 0.5 * (a1 - a0) for n in info[st["name"]][j - 1][0])]
                if held:
                    choice[X][j] = (None, "rest")
                    fired7.append(f"m.{j+1} woodwinds hold {held[0]}'s note")
            elif not same_fig(o, ox) and not same_fig(o, oy) and choice[X][j][1] == "melody" and choice[Y][j][1] == "melody":
                # (nobody on the figure, both on the tune: the trumpets take it)
                choice[Y][j] = (q, info[q][j][1])
                fired7.append(f"m.{j+1} brass takes {q}'s figure")
        if fired7:
            print("    -> trumpets' figure over the woodwinds' long notes: " + ", ".join(fired7))
    # 8. no short hops: a section doesn't switch to another part for one or two bars while the part it was following
    # keeps playing straight through them -- user, Dec 11, Ride Upper Brass 1:31 (m.77-78, Trumpet 2's long C and
    # B-flat while the horns go on A F | G) and 1:51 (m.96, Trumpet 3's two G's inside Trumpet 1, 2's B-flat C | D E-flat
    # D): "LGTM"
    ov_bars = {jj for m0, m1, _ in (overrides or []) for jj in range(m0 - 1, m1)}
    for x in secs:
        j = 1
        while j < M:
            p = choice[x][j - 1][0]
            q = choice[x][j][0]
            if not p or not q or q == p:
                j += 1
                continue
            L = 1
            while L < 3 and j + L < M and choice[x][j + L][0] == q:
                L += 1
            hop = list(range(j, j + L))
            # (Upper Brass, and only off a busier line: the part it was following has more hits in every bar of the
            # hop than the one it hopped to -- the horns' A F against Trumpet 2's one long C)
            nh = lambda pp, jj: sum(1 for n in info[pp][jj][0] if not n.get("is_grace"))  # noqa: E731
            if x == "upper-brass" and L <= 2 and not any(jj in ov_bars or jj in fired_rest for jj in hop) and all(
                    info[p][jj][1] != "rest" and nh(p, jj) > nh(q, jj) for jj in hop) \
                    and (j + L >= M or choice[x][j + L][0] != q):
                for jj in hop:
                    choice[x][jj] = (p, info[p][jj][1])
                print(f"    -> no short hop: m.{j+1}{'-' + str(j + L) if L > 1 else ''} stays with {p} (not {q})")
            j += L
    # 9. no silent gaps (Low Winds): where the part being followed rests through the first part of a bar while another
    # part plays its notes too, plus the start of the bar, the section follows that part -- user, Dec 12, Ride Low Winds
    # 2:53 (m.149): the baritone sax rests while the bass clarinet holds its E-flat on into the bar, "does the chart
    # actually drop out here"; "SGTM"
    if "low-winds" in secs:
        x = "low-winds"
        for j in range(M):
            p = choice[x][j][0]
            if not p or j in ov_bars:
                continue
            a0, a1 = bounds[j]
            pn = [n for n in info[p][j][0] if not n.get("is_grace")]
            if not pn:
                continue
            f0 = min(float(n["start"]) for n in pn)
            if f0 - a0 < 0.4 * (a1 - a0):
                continue
            # (only a real silence: the section's note from the bar before isn't still ringing into the gap)
            pp = choice[x][j - 1][0] if j else None
            last_end = max((float(n["end"]) for n in (info[pp][j - 1][0] if pp else []) if not n.get("is_grace")), default=-9)
            if last_end >= a0 + 0.5 * (f0 - a0):
                continue
            pset = {(round(float(n["start"]) * 20), int(n["midi"]) % 12) for n in pn}
            best = None
            for st in parts[x]:
                q = st["name"]
                if q == p:
                    continue
                qn = [n for n in info[q][j][0] if not n.get("is_grace")]
                if not qn or min(float(n["start"]) for n in qn) > a0 + 0.02:
                    continue
                qset = {(round(float(n["start"]) * 20), int(n["midi"]) % 12) for n in qn}
                if sum(1 for k_ in pset if any((k_[0] + d, k_[1]) in qset for d in (-1, 0, 1))) >= 0.8 * len(pset):
                    best = q
                    break
            if best:
                choice[x][j] = (best, info[best][j][1])
                print(f"    -> no silent gap: m.{j+1} follows {best} ({p} rests into the bar)")

    # 10. Low Winds takes its own line over a doubled one: it doesn't follow a part that only doubles another section's
    # line when most of Low Winds plays a line of its own -- user, Dec 12, Ride Low Winds 0:14 (m.14): the euphonium's
    # run up doubles the brass, while the bassoons, bass clarinet, baritone sax and tuba run down; "SGTM"
    if "low-winds" in secs:
        x = "low-winds"
        for j in range(M):
            p = choice[x][j][0]
            if not p or j in ov_bars:
                continue
            mine = {(round(float(n["start"]) * 20), int(n["midi"]) % 12) for n in info[p][j][0] if not n.get("is_grace")}
            if len(mine) < 2:
                continue
            dbl = False
            for y in secs:
                if y == x:
                    continue
                for st in parts[y]:
                    o = {(round(float(n["start"]) * 20), int(n["midi"]) % 12) for n in info[st["name"]][j][0]}
                    if o and sum(1 for k_ in mine if k_ in o) >= 0.8 * len(mine):
                        dbl = True
            if not dbl:
                continue
            groups = {}
            for st in parts[x]:
                q = st["name"]
                sg = tuple(sorted({(round(float(n["start"]) * 20), int(n["midi"]) % 12) for n in info[q][j][0]
                                   if not n.get("is_grace")}))
                # (a moving line of its own -- four notes or more; a few long notes under the figure aren't one: Ride
                # Low Winds 0:34.6, the tenor and baritone saxes' F-sharp figure stays; user, Dec 14: "why is the DFDF JF
                # figure different?")
                if len(sg) >= 4 and sum(1 for k_ in sg if k_ in mine) < 0.5 * len(sg):
                    groups.setdefault(sg, []).append(q)
            playing = [st["name"] for st in parts[x] if info[st["name"]][j][1] != "rest"]
            # (or most of Low Winds holds a note through the bar -- struck here or ringing on from the bar before: the
            # section holds with them -- user, Dec 14, Ride Low Winds 1:22-1:28, the tenor sax doubling the horns' B-flat
            # A G while everyone else holds E-flat, then F: "follow the rest of the low winds")
            a0, a1 = bounds[j]

            def holding(q):
                if info[q][j][1] == "held":
                    return True
                if j and info[q][j][1] == "rest":
                    return any(float(n["end"]) >= a1 - 0.05 * (a1 - a0) for n in info[q][j - 1][0])
                return False
            hold_parts = [st["name"] for st in parts[x] if st["name"] != p and holding(st["name"])]
            sounding = [st["name"] for st in parts[x] if st["name"] in playing or holding(st["name"])]
            # (only off a slow line -- three notes at most, none quicker than 0.3s: a rip or figure is worth playing,
            # Ride Low Winds 3:03)
            p_on = sorted(float(n["start"]) for n in info[p][j][0] if not n.get("is_grace"))
            slow = len(p_on) <= 3 and all(b_ - a_ >= 0.3 for a_, b_ in zip(p_on, p_on[1:]))
            if slow and len(hold_parts) >= 3 and len(hold_parts) >= 0.5 * len(sounding):
                struck = [q for q in hold_parts if info[q][j][1] == "held"]
                if struck:
                    prev = choice[x][j - 1][0] if j else None
                    q = prev if prev in struck else next((o for o in struck if any(w in o.lower() for w in BASS_WORDS)), struck[0])
                    choice[x][j] = (q, "held")
                else:
                    choice[x][j] = (None, "rest")
                print(f"    -> own line over a doubled one: m.{j+1} holds with Low Winds (not {p}, which doubles another section)")
                continue
            if len(mine) < 3:
                continue
            own = max(groups.values(), key=len, default=[])
            if len(own) >= 3 and len(own) >= 0.5 * len(playing):
                prev = choice[x][j - 1][0] if j else None
                nxt = choice[x][j + 1][0] if j + 1 < M else None
                q = prev if prev in own else nxt if nxt in own else next(
                    (o for o in own if any(w in o.lower() for w in BASS_WORDS)), own[0])
                choice[x][j] = (q, info[q][j][1])
                print(f"    -> own line over a doubled one: m.{j+1} follows {q} (not {p}, which doubles another section)")

    # (a pickup belongs with the bar it leads into: where a section takes a new part, that part's quick notes running
    # straight into the bar come with it -- Sevens 1:40, the horns' F G A-flat into their G F E-flat F lick; and a
    # section that drops out of a doubled lick drops its pickup too)
    def pickup(x, j):
        if j < 1:
            return []
        b, a = choice[x][j][0], choice[x][j - 1][0]
        if not b or b == a or not info[b][j][0]:
            return []
        if (x, j - 1) in lone_dropped:
            return []  # (a lone note dropped as a likely misread doesn't come back as a pickup)
        first = min(float(n["start"]) for n in info[b][j][0])
        ns = sorted((n for n in info[b][j - 1][0]), key=lambda n: float(n["start"]))
        run = []
        nxt = first
        for n in reversed(ns):
            if nxt - float(n["end"]) > 0.15 or float(n["end"]) - float(n["start"]) > 0.5:
                break
            run.insert(0, n)
            nxt = float(n["start"])
        if not run or len(run) > 4:
            return []
        if a and any(float(m["start"]) > float(run[0]["start"]) - 0.2 for m in info[a][j - 1][0]):
            return []
        return run
    pick_add = {j: pickup(section, j) for j in range(M)}
    pick_drop = {}
    if section == "upper-winds":
        for j in fired_rest:
            theirs = set()
            for y in secs:
                if y != section:
                    # (what the other chart plays leading into the bar: its pickup, or its own part going on)
                    src = pickup(y, j) or (info[choice[y][j][0]][j - 1][0] if choice[y][j][0] and choice[y][j - 1][0] == choice[y][j][0] else [])
                    theirs |= {(round(float(n["start"]) * 20), int(n["midi"])) for n in src}
            if theirs:
                pick_drop[j - 1] = theirs

    lead = []
    # (a hand-over to a part doubling the line an octave away keeps the register being played, for the rest of that
    # part's stretch -- keys follow the intervals, so the octave jump would read as a leap; user, Dec 9, Sevens 1:38:
    # Flute 1 hands the G G F to Clarinet 1 an octave lower, and the repeated G jumped keys; "go with A")
    def doubled_shift(q, p, js):
        pairs = []
        for jj in js:
            if not (0 <= jj < M):
                continue
            qi = {(round(float(n["start"]) * 20), int(n["midi"]) % 12): int(n["midi"]) for n in info[q][jj][0] if not n.get("is_grace")}
            for n in info[p][jj][0]:
                kk = (round(float(n["start"]) * 20), int(n["midi"]) % 12)
                if kk in qi:
                    pairs.append(qi[kk] - int(n["midi"]))
        if len(pairs) < 2:
            return None
        sh = sorted(pairs)[len(pairs) // 2]
        return sh if sh % 12 == 0 else None
    shift, prev_p, ref_p = 0, None, None
    for j in range(M):
        p, r = choice[section][j]
        # (a hand-over inside a bar: the part that had the tune plays it up to where the new part comes in on it --
        # user, Dec 9, Sevens 1:38: Trumpet 1's G F, then the horns' F G A-flat into their lick; "can I not play both?")
        handover = []
        if p and prev_p and p != prev_p and tune_by_m[j][0] and r == "melody":
            tn = tune_by_m[j][0]
            is_t = lambda n: any((round(float(n["start"]) * 20) + d, int(n["midi"]) % 12) in tn for d in (-1, 0, 1))  # noqa: E731
            pn = sorted((n for n in info[p][j][0] if not n.get("is_grace")), key=lambda n: float(n["start"]))
            entry = next((n for n in pn if is_t(n)), None)
            if entry is not None:
                e0 = float(entry["start"])
                qn = [n for n in info[prev_p][j][0] if float(n["start"]) < e0 - 0.02]
                if qn and all(is_t(n) for n in qn if not n.get("is_grace")) and not any(
                        is_t(n) for n in pn if float(n["start"]) < e0 - 0.02):
                    handover = [dict(n, staff=prev_p, midi=int(n["midi"]) + shift, end=min(float(n["end"]), e0)) for n in qn]
        if p and prev_p and p != prev_p:
            d = doubled_shift(prev_p, p, (j - 1, j))
            # (a part moves octave as a whole or not at all: only if it really doubles the part it took over from, for
            # most of its stretch -- user, Dec 11, Ride Upper Brass 0:07 / 0:29 / 1:25, the trumpets' and horns' lines
            # split across two octaves where the part only doubled the other for a bar or two; "LGTM")
            # (Upper Brass only: horns and trumpets sit an octave apart and double each other only briefly; the
            # woodwinds' octave hand-overs keep their register -- Sevens 1:38, Flute 1 to Clarinet 1, "go with A")
            if d is not None and section == "upper-brass":
                js_ = [j]
                while js_[-1] + 1 < M and choice[section][js_[-1] + 1][0] == p:
                    js_.append(js_[-1] + 1)
                tot = dbl = 0
                for jj in js_:
                    qi = {(round(float(n["start"]) * 20), int(n["midi"])) for n in info[prev_p][jj][0] if not n.get("is_grace")}
                    for n in info[p][jj][0]:
                        if n.get("is_grace"):
                            continue
                        tot += 1
                        k_ = (round(float(n["start"]) * 20), int(n["midi"]) + d)
                        if any((k_[0] + dd, k_[1]) in qi for dd in (-1, 0, 1)):
                            dbl += 1
                if tot and dbl < 0.5 * tot:
                    print(f"    -> no register shift at m.{j+1}: {p} doubles {prev_p} on {dbl}/{tot} notes")
                    d = None
            shift = shift + d if d is not None else 0
            if abs(shift) > 24:
                shift = 0
            ref_p = prev_p if d is not None else None
        elif p and not prev_p:
            shift = 0
        # (a by-ear landing, <song>.<section>_corrections.json 'landings': the bar's first note comes from the named part
        # -- the run that leads into it lands on its own note -- then the bar's part goes on; Ride 2:55, the flutes' run)
        land = []
        for lm, lp in (landings or []):
            if lm == j + 1 and lp in info and p:
                first = sorted((n for n in info[lp][j][0] if not n.get("is_grace")), key=lambda n: float(n["start"]))
                if first:
                    land = [dict(first[0], staff=lp)]
        if p:
            seg = info[p][j][0]
            if land:
                seg = [n for n in seg if float(n["start"]) > float(land[0]["start"]) + 0.02]
                lead += land
            if handover:
                h0 = max(float(n["start"]) for n in handover)
                seg = [n for n in seg if float(n["start"]) > h0 + 0.02]
                lead += handover
            if j in pick_drop:
                seg = [n for n in seg if not any((round(float(n["start"]) * 20) + d, int(n["midi"])) in pick_drop[j] for d in (-1, 0, 1))]
            # (the register shift is for the line both parts play: a note of this part's own that the part it took over
            # from doesn't play -- its pickup, its run -- stays in its written octave; user, Dec 10, Ride 1:52 the alto
            # saxes' and oboes' low pickups under the flute's held note, 2:55 the flutes' run)
            if shift and ref_p:
                rn = [m for jj in (j - 1, j, j + 1) if 0 <= jj < M for m in info[ref_p][jj][0]]

                def own_note(n):
                    # (the part it took over from is sounding something else right then: not the shared line)
                    t = float(n["start"])
                    # (and only quick notes under a note it holds: a pickup or run of its own)
                    if float(n["end"]) - t >= 0.3:
                        return False
                    here = [m for m in rn if float(m["start"]) - 0.03 <= t < float(m["end"]) - 0.01]
                    return bool(here) and all(float(m["end"]) - float(m["start"]) >= 0.4 and not (
                        abs(float(m["start"]) - t) < 0.05 and int(m["midi"]) % 12 == int(n["midi"]) % 12) for m in here)
                lead += [dict(n, staff=p, midi=int(n["midi"]) + (0 if own_note(n) else shift)) for n in seg]
            else:
                lead += [dict(n, staff=p, midi=int(n["midi"]) + shift) for n in seg]
            prev_p = p
        else:
            prev_p = None
        if j + 1 < M and pick_add.get(j + 1):
            # (the next bar's part comes in with its pickup, in the register that part will be played in; a note
            # still sounding from this bar's part is cut where the pickup starts -- Sevens m.66, Trumpet 1's held F)
            t0 = float(pick_add[j + 1][0]["start"])
            lead = [dict(n, end=t0) if float(n["start"]) < t0 < float(n["end"]) else n for n in lead]
            lead += [dict(n, staff=choice[section][j + 1][0]) for n in pick_add[j + 1]]
    lead.sort(key=lambda n: float(n["start"]))
    # 11. the octave rule (Low Winds): a note of a bass part that other low parts play an octave lower (two or more of
    # them, the same note at the same moment) takes the low octave, the bass line's; and a quick run's first note an
    # octave off from where the run goes on moves to it -- user, Dec 12, Ride Low Winds 0:06 / 2:11 / 2:15: the
    # baritone sax jumping up an octave at the ends of figures while the others stay down; "SGTM"
    if section == "low-winds":
        idx = {}
        for st in sec_staves:
            if section_of(st["name"]) != "low-winds":
                continue
            for n in st["notes"]:
                if not n.get("is_grace"):
                    idx.setdefault((round(float(n["start"]) * 20), int(n["midi"]) % 12), []).append((st["name"], int(n["midi"])))
        moved_o = 0
        for n in lead:
            stf = str(n.get("staff", ""))
            if not any(w in stf.lower() for w in BASS_WORDS) and "bass" not in stf.lower():
                continue
            k_ = (round(float(n["start"]) * 20), int(n["midi"]) % 12)
            lower = [m for q, m in idx.get(k_, []) if q != stf and m < int(n["midi"]) and (int(n["midi"]) - m) % 12 == 0]
            if lower:
                lo = min(lower)
                if sum(1 for m in lower if m == lo) >= 2:
                    n["_oct_from"] = int(n["midi"])
                    n["midi"] = lo
                    moved_o += 1
        # (a note moves with its repeats: the same note struck again within 0.4s of it -- and of each other -- moves down
        # the same octave, so a figure never splits -- user, Dec 14, Ride Low Winds 0:26: the baritone sax's F-sharp
        # F-sharp F-sharp F-sharp with only the first under the tuba's low F-sharp, "WOAH where did this FFF come from?";
        # and the walk-up into it keeps D F J, "I liked the DFJ walkup though")
        for i, n in enumerate(lead):
            if "_oct_from" not in n:
                continue
            sh = int(n["midi"]) - int(n["_oct_from"])
            pc = int(n["midi"]) % 12
            for dirn in (1, -1):
                last_t = float(n["start"])
                q = i + dirn
                while 0 <= q < len(lead) and abs(float(lead[q]["start"]) - last_t) < 0.4:
                    o = lead[q]
                    if int(o["midi"]) % 12 == pc:
                        if "_oct_from" not in o and int(o["midi"]) != int(n["midi"]):
                            o["_oct_from"] = int(o["midi"])
                            o["midi"] = int(o["midi"]) + sh
                            moved_o += 1
                        last_t = float(o["start"])
                    q += dirn
        # (and the notes inside such a group -- between two of its moved repeats -- move with it, so the figure keeps its
        # shape: the B-flat in F-sharp F-sharp F-sharp F-sharp B-flat F-sharp; user, Dec 14: "why is the DFDF JF figure
        # different?")
        mv = [i for i, n in enumerate(lead) if "_oct_from" in n]
        for a_, b_ in zip(mv, mv[1:]):
            if b_ - a_ > 1 and float(lead[b_]["start"]) - float(lead[a_]["start"]) < 0.6:
                sh = int(lead[a_]["midi"]) - int(lead[a_]["_oct_from"])
                if sh == int(lead[b_]["midi"]) - int(lead[b_]["_oct_from"]):
                    for q in range(a_ + 1, b_):
                        if "_oct_from" not in lead[q]:
                            lead[q]["_oct_from"] = int(lead[q]["midi"])
                            lead[q]["midi"] = int(lead[q]["midi"]) + sh
                            moved_o += 1
        for n in lead:
            n.pop("_oct_from", None)
        for i in range(len(lead) - 2):
            a, b, c = lead[i], lead[i + 1], lead[i + 2]
            if float(b["start"]) - float(a["start"]) > 0.25 or float(c["start"]) - float(b["start"]) > 0.25:
                continue
            d1, d2 = int(b["midi"]) - int(a["midi"]), int(c["midi"]) - int(b["midi"])
            if 0 < abs(d2) <= 3 and abs(d1) >= 10:
                alt = int(a["midi"]) + 12 * round(d1 / 12)
                if 0 < abs(int(b["midi"]) - alt) <= 3 and (int(b["midi"]) - alt) * d2 > 0:
                    a["midi"] = alt
                    moved_o += 1
        if moved_o:
            print(f"    -> octave rule: {moved_o} bass note(s) to the bass line's octave")
    # (a held note that another part's figure cuts off within half a second is dropped, so the chart goes straight into
    # the figure -- user, Dec 9, Sevens 1:45: the horns' held G swallowed the trumpets' entrance on the same G, "jumping
    # weirdly from a single hold into a different figure")
    keep = []
    for i, n in enumerate(lead):
        nxt = next((m for m in lead[i + 1:] if float(m["start"]) > float(n["start"]) + 0.02), None)
        if nxt is not None and nxt.get("staff") != n.get("staff") and float(n["end"]) - float(n["start"]) >= 0.4 \
                and float(nxt["start"]) < float(n["end"]) - 0.05 and float(nxt["start"]) - float(n["start"]) <= 0.5 \
                and int(nxt["midi"]) % 12 == int(n["midi"]) % 12 \
                and not any(abs(float(m["start"]) - float(n["start"])) < 0.02 and m is not n for m in lead):
            continue  # (the figure comes in on the held note's own pitch, so the hold would swallow its first note)
        keep.append(n)
    lead = keep
    report = []
    run = None
    for j in range(M + 1):
        cur = choice[section][j] if j < M else (None, None)
        key = (cur[0], cur[1] if cur[1] != "rest" else "rest")
        if run and run[2] == key:
            run[1] = j
        else:
            if run:
                report.append((run[0] + 1, run[1] + 1, run[2]))
            run = [j, j, key] if j < M else None
    return lead, report
