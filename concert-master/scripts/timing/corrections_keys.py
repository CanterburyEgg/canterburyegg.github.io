"""<song>_corrections.json 'keys' (by ear / by eye): a lead note pinned to a key, a one-off pin (7th field 20 + key:
D 0, F 1, J 2, K 3; the ghost keys S 4, L 5) that the chart keeps and that never votes for other statements of the phrase.

Each entry names the note by its time in the recording ('time', audio seconds, within 0.03 s) and gives 'key' (one
of D F J K). 'votes': true makes it the phrase's usual fingering (7th field 30 + key), which other statements of the
phrase follow, instead of a one-off. An entry that matches no lead note is reported.
"""
import json
from pathlib import Path

KEYS = "DFJKSL"  # (S and L: the ghost keys, one-off pins only -- 24 / 25)


def run(ns):
    sp, mo = ns.get("score_path"), ns.get("melody_out")
    if sp is None or not isinstance(mo, list) or not mo:
        return
    corr = Path(__file__).resolve().parents[1] / f"{sp.stem.lower()}_corrections.json"
    if not corr.exists():
        return
    pins = json.loads(corr.read_text(encoding="utf-8")).get("keys", [])
    n = 0
    for p in pins:
        t0 = float(p["time"])
        ks = [k for k in range(len(mo)) if abs(float(mo[k][0]) - t0) < 0.03]
        if not ks:
            print(f"    [keys] no lead note at {t0}")
            continue
        k = min(ks, key=lambda q: abs(float(mo[q][0]) - t0))
        while len(mo[k]) < 7:
            mo[k].append(0)
        # ('votes': the phrase's usual fingering, 30 + key, so its other statements follow it; else a one-off, 20 + key)
        mo[k][6] = (30 if p.get("votes") and p["key"] in "DFJK" else 20) + KEYS.index(p["key"])
        n += 1
    if n:
        print(f"    -> key pins: {n}")
