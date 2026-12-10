"""Gaps in the tune, filled from the score (user, Dec 10: the engine's taps on drum hits it hears in the recording are
replaced by the band's own notes -- Arabesque 2:26, "I hear the trumpets on that note ... might as well pick up the
whole pattern"; the opening's hits before the flute solo, "why we wouldn't jump to perhaps the hold in the low winds at
those moments, since the flute isn't playing during them").

Where the lead rests 1.5s or more and the recording has a drum hit in the gap that the engine would have tapped (strong
enough, 0.72s clear of the lead, not outshone by a sharper hit within 0.4s), the chart takes the band's line there:
  - the strongest attack in the gap: the most parts striking together, then the longest note;
  - of the parts striking it, the one with the most notes in the gap (then the highest): all its notes in the gap;
  - a note still sounding when the tune comes back is held until just before it;
  - the score's clock is only guessed through a rest, so the line moves to the recording's drum hit (within 0.5s) on its
    strongest attack.
No score attack in the gap: nothing. Not in section charts (their own rules fill them).
"""
import os

GAP = 1.5
CLEAR = 0.72
SNAP = 0.5
DRUMISH = ("timp", "perc", "mallet", "drum", "cymbal", "bell", "xylo", "glock", "chime", "marimba", "vib")


def run(ns):
    if os.environ.get("CM_SECTION"):
        return
    mo, warped, staves, impacts = ns.get("melody_out"), ns.get("warped"), ns.get("staves"), ns.get("impacts")
    if not isinstance(mo, list) or not isinstance(warped, list) or len(mo) != len(warped) or not mo or not staves:
        return
    imps = [list(i) for i in (impacts or []) if isinstance(i, (list, tuple)) and len(i) >= 2]
    order = sorted(range(len(mo)), key=lambda k: float(mo[k][0]))
    pts = sorted((float(warped[k]["score_start"]), float(mo[k][0])) for k in order if "score_start" in warped[k])

    def at(s):
        if not pts:
            return None
        if s <= pts[0][0]:
            return pts[0][1] - (pts[0][0] - s)
        for (s_a, a_a), (s_b, a_b) in zip(pts, pts[1:]):
            if s_a <= s <= s_b and s_b > s_a:
                return a_a + (s - s_a) * (a_b - a_a) / (s_b - s_a)
        return pts[-1][1] + (s - pts[-1][0])

    band = [st for st in staves if not st.get("is_drum") and not any(w in st["name"].lower() for w in DRUMISH)]
    gaps = [(0.0, float(mo[order[0]][0]), None, order[0])]
    for a, b in zip(order, order[1:]):
        gaps.append((float(mo[a][1]), float(mo[b][0]), a, b))

    new_rows = []
    for g0, g1, ka, kb in gaps:
        if g1 - g0 < GAP:
            continue
        trig = []
        for i, im in enumerate(imps):
            t, st_ = float(im[0]), float(im[1])
            sharp = float(im[2]) if len(im) > 2 else 0.0
            # (a very sharp hit that outshines its neighbours may sit 0.5s from the lead; the song's start needs no
            # clearance before it)
            outshines = sharp >= 3.5 and any(k != i and abs(float(o[0]) - t) < 0.4 and len(o) > 2 and 0 < float(o[2]) and sharp >= 1.5 * float(o[2]) for k, o in enumerate(imps))
            clr = 0.5 if outshines else CLEAR
            if not ((ka is None and t >= 0.22) or t >= g0 + clr) or t > g1 - clr or st_ < 0.40:
                continue
            if sharp > 0 and any(k != i and abs(float(o[0]) - t) < 0.4 and len(o) > 2 and float(o[2]) >= 1.5 * sharp for k, o in enumerate(imps)):
                continue
            trig.append(t)
        if not trig:
            continue
        s0 = float(warped[ka]["score_start"]) + float(warped[ka].get("score_dur", 0)) if ka is not None else -1e9
        s1 = float(warped[kb]["score_start"])
        hits = {}
        for st in band:
            for n in st["notes"]:
                s = float(n["start"])
                if s0 - 0.01 <= s < s1 - 0.05:  # (from the lead's last note's end on: a landing struck right as it ends)
                    hits.setdefault(round(s * 50), []).append((st["name"], n))
        if not hits:
            continue
        key = max(hits, key=lambda q: (len({p for p, _ in hits[q]}), max(float(n["end"]) - float(n["start"]) for _, n in hits[q])))
        parts = {p for p, _ in hits[key]}

        def notes_of(p):
            st = next(s for s in band if s["name"] == p)
            return sorted((n for n in st["notes"] if s0 - 0.01 <= float(n["start"]) < s1 - 0.05), key=lambda n: float(n["start"]))

        # (ties: the higher line, then winds and brass before strings -- Arabesque 2:26, "I hear the trumpets" -- then by name)
        strings = ("violin", "viola", "cello", "bass", "harp", "piano")
        pick = max(sorted(parts), key=lambda p: (len(notes_of(p)), max(int(n["midi"]) for n in notes_of(p)),
                                                 not any(w in p.lower() for w in strings) or "clarinet" in p.lower()))
        line = notes_of(pick)
        # (one note per moment: the top of a chord)
        ded = []
        for n in line:
            if ded and abs(float(n["start"]) - float(ded[-1]["start"])) < 0.02:
                if int(n["midi"]) > int(ded[-1]["midi"]):
                    ded[-1] = n
                continue
            ded.append(n)
        line = ded
        t_key = at(key / 50)
        near = min(trig, key=lambda t: abs(t - t_key)) if t_key is not None else None
        # (before the tune's first note there's no clock at all: the line starts on the recording's first drum hit)
        shift = near - t_key if near is not None and (abs(near - t_key) <= SNAP or ka is None) else 0.0
        for n in line:
            t0 = at(float(n["start"]))
            if t0 is None:
                continue
            t0 += shift
            if not ((ka is None and t0 >= 0.2) or t0 >= g0 - 0.02) or t0 > g1 - 0.2:
                continue
            t0 = max(t0, g0 + 0.02)
            if float(n["end"]) >= s1 - 0.05:
                t1 = g1 - 0.15
            else:
                t1 = min(g1 - 0.15, at(float(n["end"])) + shift - 0.02)
            t1 = max(t0 + 0.05, t1)
            new_rows.append((t0, t1, int(n["midi"]), pick, float(n["start"]), float(n["end"]) - float(n["start"]), kb))
        print(f"    -> gap {g0:.2f}-{g1:.2f}: {pick}, {len(line)} note(s) from the score (drum hit at {near if near is not None else trig[0]:.2f})")

    if not new_rows:
        return
    for t0, t1, m, p, ss, sd, kb in new_rows:
        w = dict(warped[kb])
        for k in list(w):
            if k.startswith("is_") or k in ("lane_hint", "local_hint", "chord_lane", "roll_lane", "keep_hold", "rhythm_to",
                                            "rhythm_end", "pre_rhythm_t", "pre_rhythm_e"):
                w.pop(k)
        w.update({"start": t0, "end": t1, "midi": m, "staff": p, "score_start": ss, "score_dur": sd, "is_gap_fill": True})
        mo.append([round(t0, 4), round(t1, 4), m, 0.8, 1, 0.9])
        warped.append(w)
    idx = sorted(range(len(mo)), key=lambda k: float(mo[k][0]))
    mo[:] = [mo[k] for k in idx]
    warped[:] = [warped[k] for k in idx]
