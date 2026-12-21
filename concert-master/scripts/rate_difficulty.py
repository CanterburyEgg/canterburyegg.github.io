#!/usr/bin/env python3
"""
Concert Master difficulty rater (DFJK charts, Easy & Hard).

Plays each song's real chart through the live `audio-engine.js` (via macOS JavaScriptCore, same harness as
`verify_completed_songs.py`) and scores it on two axes, in the spirit of osu!/StepMania strain ratings:

  1. BURST (55%): every note adds effort ~ 1 / (time since the SAME hand last played), x1.35 for a repeated key,
     +0.6 for holds. Strain accumulates and decays with a 1s half-life; the song's hardest seconds are summed with
     a 0.9 falloff (sum of top per-second peaks * 0.9^i / 10).
  2. ENDURANCE (45%): 2 x mean strain across the hardest 60-second window, plus a long-stream bonus
     2 * log2(1 + longest unbroken stream seconds / 10)  (stream = consecutive notes < 0.36s apart).

Final score -> rating:  < 8 = 0 (Warm-up)  |  8-12 = 1  |  12-16 = 2  |  16-27 = 3  |  27-36 = 4  |  >= 36 = 5 (extra-hard)
Ghost keys follow the rating: a full chart rated 3+ may use them; a section chart may when its full chart does.

Usage:
  python3 concert-master/scripts/rate_difficulty.py          # rate every song and write concert-master/ratings.json
"""

import json
import math
import sys
from pathlib import Path

import numpy as np

ROOT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(Path(__file__).resolve().parent))
from verify_completed_songs import build_chart_via_jsc  # noqa: E402

OUT_PATH = ROOT_DIR / "ratings.json"

# Song id (as used in game.js BUILTIN_REPERTOIRE) -> sidecar chart
SONGS = {
    "sound-of-guthix": "sound-of-guthix.cadenza.json",
    "sevens": "sevens.cadenza.json",
    "ride": "ride.cadenza.json",
    "what-we-do": "what-we-do.cadenza.json",
    "arabesque": "arabesque.cadenza.json",
    "jupiter": "jupiter.cadenza.json",
    "mars": "mars.cadenza.json",
    "mercury": "mercury.cadenza.json",
    "gnome-village-2": "gnome-village-2.cadenza.json",
    "sea-shanty-2": "sea-shanty-2.cadenza.json",
    "maslanka4": "maslanka-symphony-4.cadenza.json",
}

SECTIONS = ("upper-winds", "upper-brass", "low-winds", "percussion", "strings")

# (re-fit Dec 20 to five blind reviewers' ratings of all 22 charts -- they agreed with the order but put only Guthix at
# 0, Jupiter and Sevens at 3, and no chart clearly at 5: Guthix 0; Gnome Village, Sevens Low Winds / Upper Brass 1;
# Sea Shanty and most brass / low winds sections 2; Sevens, Jupiter, Ride, What We Do, Mars, the Percussion charts 3;
# Mercury, Arabesque and its Upper Winds 4. Weighting ghost keys in quick runs was tried and fit them worse.)
BANDS = [(8.0, 0), (12.0, 1), (16.0, 2), (27.0, 3), (36.0, 4)]


def score_to_rating(score: float) -> int:
    for limit, rating in BANDS:
        if score < limit:
            return rating
    return 5


GHOST_FLOOR = 3
RATE_CHORD = 1.0
RATE_IRREGULAR = 1.3
RATE_DENSITY = 0.5


def ghost_floor(rating: int, lanes) -> int:
    """(no longer used: the ghost keys follow the rating now, not the other way round -- see ghost_policy)"""
    return max(rating, GHOST_FLOOR) if any(ln >= 4 for ln in lanes) else rating


def strain_curve(times, lanes, holds, chords=None):
    strain = 0.0
    last_t = None
    prev_gap = None
    last_lane = {0: None, 1: None}
    last_hand_t = {0: -9.0, 1: -9.0}
    curve = []
    for t, ln, hd in zip(times, lanes, holds):
        if last_t is not None:
            strain *= 0.5 ** ((t - last_t) / 1.0)
        hand = 0 if ln <= 1 else 1
        effort = 1.0 / max(0.06, t - last_hand_t[hand])
        # (and the sheer density of notes, whichever hand: hands that take turns still have to keep up with every
        # note -- the Percussion charts' grooves)
        if last_t is not None:
            effort += RATE_DENSITY / max(0.06, t - last_t)
        if last_lane[hand] == ln:
            effort *= 1.35
        if hd:
            effort += 0.6
        # (a chord is more than one note: each extra key struck with it adds half a note's effort -- the Percussion
        # charts are mostly chords and rated far too low without it: user, Dec 18, "the arabesque percussion at a 2
        # looks SHOCKING to me")
        if chords is not None:
            effort *= 1.0 + RATE_CHORD * chords[len(curve)]
        # (a change of rhythm -- the gap to this note not the same as, or double / half, the one before -- is harder to
        # read than a steady stream: the Percussion charts' syncopated grooves, user, Dec 18: "sheer density of notes
        # and rhythm is more important")
        if prev_gap is not None and last_t is not None:
            g = t - last_t
            if g > 0.02 and prev_gap > 0.02:
                r = abs(math.log2(g / prev_gap))
                if min(r, abs(r - 1.0)) > 0.25:
                    effort *= RATE_IRREGULAR
        if last_t is not None:
            prev_gap = t - last_t
        strain += effort * 0.15
        curve.append(strain)
        last_t = t
        last_hand_t[hand] = t
        last_lane[hand] = ln
    return np.array(curve)


def rolls_and_trills(sidecar: Path, density: str):
    """[(start, end, lane_a, lane_b, rate)] for the chart's rolls and trills, from the live engine."""
    import re
    import subprocess
    from verify_completed_songs import AUDIO_ENGINE_JS, JSC_BIN
    js = re.sub(r"\bexport\s+", "", AUDIO_ENGINE_JS.read_text(encoding="utf-8"))
    js += f"""
const sc = JSON.parse(readFile({json.dumps(str(sidecar))}));
const ch = buildChart(hydrateSidecarFeatures(sc, null), {{ keyMode: '4k', density: {json.dumps(density)} }});
const out = [];
for (const n of ch.notes) {{
  if (n.roll) out.push([n.roll.start, n.roll.end, n.roll.lanes[0], n.roll.lanes[1], n.roll.rate]);
  if (n.trill) out.push([n.trill.start || n.time, n.endTime, n.lane, n.trill.lane, n.trill.rate]);
}}
print(JSON.stringify(out));
"""
    tmp = Path("/tmp/cadenza_rate_rolls.js")
    tmp.write_text(js, encoding="utf-8")
    try:
        res = subprocess.run([JSC_BIN, str(tmp)], capture_output=True, text=True, check=True)
        return json.loads(res.stdout.strip().splitlines()[-1])
    finally:
        tmp.unlink(missing_ok=True)


def rate_chart(sidecar: Path, density: str) -> dict:
    dur = float(json.loads(sidecar.read_text())["duration"])
    every = build_chart_via_jsc(sidecar, key_mode="4k", density=density)
    notes = sorted((n for n in every if not n["isChordPartner"]), key=lambda n: n["time"])
    partners = [n["time"] for n in every if n["isChordPartner"]]
    # (rolls and trills count as one note each: they aren't hard -- user, Dec 18: "the rolls ... are not difficult and
    # should not factor in")
    t = np.array([n["time"] for n in notes])
    lanes = [n["lane"] for n in notes]
    holds = [n["type"] == "hold" for n in notes]
    if len(t) < 10:
        return {"score": 0.0, "rating": 0, "notes": int(len(t))}
    import bisect as _bs
    partners.sort()
    chords = [_bs.bisect_right(partners, x + 0.02) - _bs.bisect_left(partners, x - 0.02) for x in t]
    s = strain_curve(t, lanes, holds, chords)

    per_sec = np.zeros(int(dur) + 2)
    for ti, si in zip(t, s):
        per_sec[int(ti)] = max(per_sec[int(ti)], si)
    top = np.sort(per_sec)[::-1]
    burst = float(np.sum(top * (0.9 ** np.arange(len(top))))) / 10.0

    best60 = 0.0
    for a in np.arange(0.0, max(1.0, dur - 60.0), 1.0):
        m = (t >= a) & (t < a + 60.0)
        if m.any():
            best60 = max(best60, float(np.mean(s[m])))
    gaps = np.diff(t)
    longest_span, run_start = 0.0, 0
    for i, g in enumerate(gaps):
        if g >= 0.36:
            longest_span = max(longest_span, float(t[i] - t[run_start]))
            run_start = i + 1
    longest_span = max(longest_span, float(t[-1] - t[run_start]))
    endurance = 2.0 * best60 + 2.0 * math.log2(1.0 + longest_span / 10.0)

    score = 0.55 * burst + 0.45 * endurance
    return {
        "score": round(score, 2),
        "rating": score_to_rating(score),
        "ghosts": int(sum(1 for ln in lanes if ln >= 4)),
        "burst": round(burst, 2),
        "endurance": round(endurance, 2),
        "notes": int(len(t)),
    }


GHOST_EXEMPT = {"maslanka4"}  # (not one of the charts being tuned)


def _set_ghost_policy(sidecar: Path, off: bool) -> bool:
    """Turn the ghost keys off (ghostNotes: false, marked ghostPolicy so a rebuild keeps it) or lift a policy-set
    false. A false set by hand, for taste (Mars, Percussion), is never lifted. True when the sidecar changed."""
    d = json.loads(sidecar.read_text(encoding="utf-8"))
    if off:
        if d.get("ghostNotes") is False:
            return False
        d["ghostNotes"], d["ghostPolicy"] = False, "rating"
    else:
        if not d.get("ghostPolicy"):
            return False
        d.pop("ghostNotes", None)
        d.pop("ghostPolicy", None)
    sidecar.write_text(json.dumps(d, separators=(",", ":")), encoding="utf-8")
    return True


GHOST_MIN = 6  # (five or fewer ghost keys in a whole chart: off -- user, Dec 20: Mars had just two)


def _few_ghosts(r: dict) -> bool:
    return 0 < r.get("ghosts", 0) < GHOST_MIN


def ghost_policy(song_id: str, sidecar: Path, hard: dict) -> dict:
    """The ghost keys follow the rating (user, Dec 18): a full chart may use them only when rated 3 or higher, and
    (Dec 20) only when it has more than five of them -- "if there are five or fewer ghost keys across the whole chart,
    re-trigger the switch off". Applied automatically: the sidecar gets ghostNotes: false and the chart is rated
    again; a policy-set false is lifted when both hold again. Returns the (re-)rating."""
    if song_id in GHOST_EXEMPT:
        return hard
    if (hard["rating"] < 3 and hard.get("ghosts", 0) > 0) or _few_ghosts(hard):
        if _set_ghost_policy(sidecar, True):
            print(f"  ghost keys off: {song_id} (rated {hard['rating']}, {hard.get('ghosts', 0)} ghost keys)")
            return rate_chart(sidecar, "more")
        return hard
    if hard["rating"] >= 3 and _set_ghost_policy(sidecar, False):
        tried = rate_chart(sidecar, "more")
        if _few_ghosts(tried) or tried["rating"] < 3:
            _set_ghost_policy(sidecar, True)  # (still too few: back off, no flip-flopping between runs)
            return hard
        print(f"  ghost keys back on: {song_id} is rated {tried['rating']}, {tried['ghosts']} ghost keys")
        return tried
    return hard


def section_ghost_policy(song_id: str, part: str, sc: Path, full_has_ghosts: bool):
    """A section chart follows its full chart, whatever its own rating: ghost keys when the full chart has them, none
    when it doesn't -- and none when it would only have five or fewer of its own. (Percussion never uses them.) True
    when the sidecar changed."""
    if song_id in GHOST_EXEMPT or part == "percussion":
        return False
    if not full_has_ghosts:
        return _set_ghost_policy(sc, True)
    d = json.loads(sc.read_text(encoding="utf-8"))
    was_off = d.get("ghostNotes") is False
    lifted = _set_ghost_policy(sc, False)
    if d.get("ghostNotes") is False and not d.get("ghostPolicy"):
        return False  # (a false set by hand stays)
    if _few_ghosts(rate_chart(sc, "more")):
        _set_ghost_policy(sc, True)
        return not was_off
    return lifted


def main():
    out = {}
    for song_id, fname in SONGS.items():
        sidecar = ROOT_DIR / "audio" / fname
        if not sidecar.exists():
            continue
        hard = ghost_policy(song_id, sidecar, rate_chart(sidecar, "more"))
        full_has_ghosts = hard.get("ghosts", 0) > 0
        easy = rate_chart(sidecar, "fewer")
        out[song_id] = {"hard": hard, "easy": easy}
        stars = "♬♬♬♬" if hard["rating"] == 5 else ("♩" * hard["rating"] + "○" * (4 - hard["rating"]))
        print(f"{song_id:16s} HARD {hard['score']:6.2f} -> {hard['rating']} {stars:5s} | EASY {easy['score']:6.2f} -> {easy['rating']}")
        # (each section chart rated on its own too, as "<song>:<section>" -- user, Dec 18: "please give each chart its own
        # difficulty")
        stem = fname[: -len(".cadenza.json")]
        for part in SECTIONS:
            sc = ROOT_DIR / "audio" / f"{stem}.{part}.cadenza.json"
            if not sc.exists():
                continue
            if section_ghost_policy(song_id, part, sc, full_has_ghosts):
                now_off = json.loads(sc.read_text(encoding="utf-8")).get("ghostNotes") is False
                print(f"  ghost keys {'off' if now_off else 'on'}: {song_id} {part}")
            ph, pe = rate_chart(sc, "more"), rate_chart(sc, "fewer")
            out[f"{song_id}:{part}"] = {"hard": ph, "easy": pe}
            print(f"  {part:14s} HARD {ph['score']:6.2f} -> {ph['rating']} | EASY {pe['score']:6.2f} -> {pe['rating']}")
    OUT_PATH.write_text(json.dumps(out, indent=2), encoding="utf-8")
    print(f"Wrote {OUT_PATH}")


if __name__ == "__main__":
    main()
