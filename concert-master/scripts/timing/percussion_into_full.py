"""The full chart's drum passages are the Percussion chart's (user, Dec 10: "for the parts tracking drums, they should
match the percussion chart"). Wherever the full chart's tune is a percussion part -- a run of percussion-staff notes
that includes the drums themselves (Sevens m.95-103, the drum break) -- its notes are replaced by the Percussion
section chart's notes there (times, keys, holds, rolls and chords), read from audio/<song>.percussion.cadenza.json.
Not in section builds; nothing happens if the song has no Percussion chart.
"""
import json
import os
from pathlib import Path

PERC_WORDS = ("percussion", "drum", "mallet", "timpani", "bells", "xylo", "glock", "chime")
DRUM_WORDS = ("percussion", "drum")
JOIN = 1.5


def run(ns):
    if os.environ.get("CM_SECTION"):
        return
    sp, mo, warped = ns.get("score_path"), ns.get("melody_out"), ns.get("warped")
    if sp is None or not isinstance(mo, list) or not isinstance(warped, list) or len(mo) != len(warped) or not mo:
        return
    side = Path(__file__).resolve().parents[2] / "audio" / f"{sp.stem.lower()}.percussion.cadenza.json"
    if not side.exists():
        return
    perc = json.loads(side.read_text(encoding="utf-8"))

    def is_perc(k):
        return any(w in str(warped[k].get("staff", "")).lower() for w in PERC_WORDS)

    def is_drum(k):
        # (a drum staff, or the drum notes a mallet-percussion staff carries -- unpitched, written low: Sevens' fanfare
        # "Mallet Perc" staff holds the drum break)
        return is_perc(k) and (any(w in str(warped[k].get("staff", "")).lower() for w in DRUM_WORDS) or int(mo[k][2]) <= 50
                               or bool(warped[k].get("is_perc_tap")))

    spans = []
    for k in range(len(mo)):
        if not is_perc(k):
            continue
        t0, t1 = float(mo[k][0]), max(float(mo[k][0]), float(mo[k][1]))
        if spans and t0 - spans[-1][1] < JOIN and all(is_perc(q) for q in range(spans[-1][3], k + 1)):
            spans[-1][1] = max(spans[-1][1], t1)
            spans[-1][2] = spans[-1][2] or is_drum(k)
            spans[-1][3] = k
        else:
            spans.append([t0, t1, is_drum(k), k])
    spans = [(a - 0.03, b + 0.03) for a, b, d, _ in spans if d]
    if not spans:
        return
    inside = lambda t: any(a <= t <= b for a, b in spans)  # noqa: E731
    # (score times for the Percussion chart's notes: the full chart's own note at the same moment if it had one, else
    # read off the full chart's clock around it -- so the clock the section charts share doesn't move)
    pts = sorted((float(w["score_start"]), float(r[0])) for r, w in zip(mo, warped) if "score_start" in w)

    def score_at(t):
        for (s_a, a_a), (s_b, a_b) in zip(pts, pts[1:]):
            if a_a <= t <= a_b and a_b > a_a:
                return s_a + (t - a_a) * (s_b - s_a) / (a_b - a_a)
        return pts[-1][0] + (t - pts[-1][1]) if pts else t

    keep = [k for k in range(len(mo)) if not inside(float(mo[k][0]))]
    removed = len(mo) - len(keep)
    new_mo = [mo[k] for k in keep]
    new_w = [warped[k] for k in keep]
    added = 0
    for r in perc.get("melodyNotes", []):
        if inside(float(r[0])):
            new_mo.append(list(r))
            s = score_at(float(r[0]))
            new_w.append({"start": float(r[0]), "end": float(r[1]), "midi": int(r[2]), "staff": "Percussion (section chart)",
                          "score_start": s, "score_dur": max(0.05, score_at(float(r[1])) - s)})
            added += 1
    idx = sorted(range(len(new_mo)), key=lambda k: float(new_mo[k][0]))
    mo[:] = [new_mo[k] for k in idx]
    warped[:] = [new_w[k] for k in idx]
    ch = [h for h in (ns.get("chord_hits") or []) if not inside(float(h[0]))]
    ch += [list(h) for h in perc.get("chordHits", []) if inside(float(h[0]))]
    ns["chord_hits"] = sorted(ch, key=lambda h: float(h[0]))
    print(f"    -> drum passages from the Percussion chart: {', '.join(f'{a:.2f}-{b:.2f}' for a, b in spans)} "
          f"({removed} notes out, {added} in)")
