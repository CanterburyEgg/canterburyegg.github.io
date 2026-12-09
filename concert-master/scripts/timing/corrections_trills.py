"""<song>_corrections.json 'trills' (by ear): a lead note the players trill becomes a trill in the game: a hold (9th
field 1) with the 10th field 1, so the chart adds rapid taps on the key above while it's held (user, Dec 8: "a hold
plus rapid taps of another key. So like hold J plus tap K a bunch").

Each entry names the note by its score start ('score_start', score seconds, within 0.03 s) or, failing that, by its
time in the recording ('time', audio seconds, within 0.12 s). An entry that matches no lead note is reported, so a
trill in a part the lead isn't following doesn't vanish silently.
"""
import json
from pathlib import Path


def run(ns):
    sp, mo, warped = ns.get("score_path"), ns.get("melody_out"), ns.get("warped")
    if sp is None or not isinstance(mo, list) or not isinstance(warped, list) or len(mo) != len(warped):
        return
    corr = Path(__file__).resolve().parents[1] / f"{sp.stem.lower()}_corrections.json"
    if not corr.exists():
        return
    for tr in json.loads(corr.read_text(encoding="utf-8")).get("trills", []):
        if "score_start" in tr:
            s0 = float(tr["score_start"])
            ks = [k for k in range(len(mo)) if abs(float(warped[k].get("score_start", -99)) - s0) < 0.03]
        else:
            t0 = float(tr["time"])
            ks = [k for k in range(len(mo)) if abs(float(mo[k][0]) - t0) < 0.12]
        if not ks:
            print(f"    [trills] no lead note at {tr}")
            continue
        k = min(ks, key=lambda q: abs(float(mo[q][0]) - float(tr.get("time", mo[q][0]))))
        while len(mo[k]) < 10:
            mo[k].append(0)
        mo[k][8] = 1
        mo[k][9] = 1
