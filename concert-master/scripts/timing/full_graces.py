"""Grace notes in the full chart from the concert parts (user, Dec 9-10: the grace notes the section charts found
belong in the full Sevens chart too -- "I certainly meant grace notes to Sevens"). The full chart is built from a
score that leaves them out; the concert parts (scores/<song>.concert_parts.json, on the same measure grid) have them.
Where the full chart's tune plays a note a concert part leads into with a grace note (same moment, same pitch class),
the grace goes in just before it, at the tune's octave, if there's room (0.12s clear of the note before).
Not in section builds (they take the parts' graces themselves).
"""
import json
import os
from pathlib import Path

LEAD = 0.07
ROOM = 0.12


def run(ns):
    if os.environ.get("CM_SECTION"):
        return
    sp, mo, warped = ns.get("score_path"), ns.get("melody_out"), ns.get("warped")
    if sp is None or not isinstance(mo, list) or not isinstance(warped, list) or len(mo) != len(warped) or not mo:
        return
    cp = sp.with_name(f"{sp.stem}.concert_parts.json")
    if not cp.exists():
        return
    graces = []  # (main score start, main pitch class, interval grace - main)
    for st in json.loads(cp.read_text(encoding="utf-8"))["staves"]:
        ns_ = sorted(st["notes"], key=lambda n: float(n["start"]))
        for i, g in enumerate(ns_):
            if not g.get("is_grace"):
                continue
            m = next((n for n in ns_[i + 1:] if not n.get("is_grace")), None)
            if m is None or float(m["start"]) - float(g["start"]) > 0.25:
                continue
            graces.append((float(m["start"]), int(m["midi"]) % 12, int(g["midi"]) - int(m["midi"])))
    if not graces:
        return
    order = sorted(range(len(mo)), key=lambda k: float(mo[k][0]))
    adds = []
    for pos, k in enumerate(order):
        w = warped[k]
        if "score_start" not in w or "perc" in str(w.get("staff", "")).lower():
            continue
        s, pc = float(w["score_start"]), int(mo[k][2]) % 12
        hit = [iv for gs, gpc, iv in graces if abs(gs - s) < 0.05 and gpc == pc and iv != 0]
        if not hit:
            continue
        iv = max(set(hit), key=hit.count)
        t = float(mo[k][0]) - LEAD
        prev = order[pos - 1] if pos > 0 else None
        if prev is not None and t - float(mo[prev][0]) < ROOM:
            continue
        adds.append((t, int(mo[k][2]) + iv, k))
    for t, m, k in adds:
        row = [round(t, 4), round(t + 0.05, 4), m] + list(mo[k][3:6]) + [0, 0, 0, 0, 0, 0, 1]  # (13th field: a grace)
        w = dict(warped[k])
        for key in list(w):
            if key.startswith("is_") or key in ("lane_hint", "local_hint", "rhythm_to", "rhythm_end", "pre_rhythm_t", "pre_rhythm_e"):
                w.pop(key)
        w.update({"start": t, "end": t + 0.05, "midi": m, "is_grace": True,
                  "score_start": float(warped[k]["score_start"]) - 0.06, "score_dur": 0.05})
        mo.append(row)
        warped.append(w)
    if adds:
        idx = sorted(range(len(mo)), key=lambda q: float(mo[q][0]))
        mo[:] = [mo[q] for q in idx]
        warped[:] = [warped[q] for q in idx]
        print(f"    -> grace notes from the concert parts: {len(adds)} at " + ", ".join(f"{t:.2f}" for t, _, _ in adds))
