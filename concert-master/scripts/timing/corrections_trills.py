"""<song>_corrections.json 'trills' (by ear): a lead note the players trill becomes a trill in the game: a hold (9th
field 1) with the 10th field 1, so the chart adds rapid taps on the key above while it's held (user, Dec 8: "a hold
plus rapid taps of another key. So like hold J plus tap K a bunch").

Each entry names the note by its score start ('score_start', score seconds, within 0.03 s) or, failing that, by its
time in the recording ('time', audio seconds, within 0.12 s). 'trill_start' (audio seconds, optional): the
trilling begins later than the note. An entry that matches no lead note is reported, so a
trill in a part the lead isn't following doesn't vanish silently.
"""
import json
import os
from pathlib import Path


def run(ns):
    sp, mo, warped = ns.get("score_path"), ns.get("melody_out"), ns.get("warped")
    if sp is None or not isinstance(mo, list) or not isinstance(warped, list) or len(mo) != len(warped):
        return
    corr = Path(__file__).resolve().parents[1] / f"{sp.stem.lower()}_corrections.json"
    trills = json.loads(corr.read_text(encoding="utf-8")).get("trills", []) if corr.exists() else []
    # (a section chart takes the full chart's trills too, where it plays the trilled note itself -- same moment, same
    # pitch class as the full chart's note; user, Dec 10, Ride's Upper Winds: "trills seem to be gone?")
    if os.environ.get("CM_SECTION") and "." in sp.stem:
        base = Path(__file__).resolve().parents[1] / f"{sp.stem.split('.')[0].lower()}_corrections.json"
        full = Path(__file__).resolve().parents[2] / "audio" / f"{sp.stem.split('.')[0].lower()}.cadenza.json"
        if base.exists() and full.exists():
            fm = json.loads(full.read_text(encoding="utf-8")).get("melodyNotes", [])
            import re
            import sections as _sections
            for tr in json.loads(base.read_text(encoding="utf-8")).get("trills", []):
                # (the trill's own instrument, named first in its note -- "Oboe's trilled G" -- must be this section's)
                m_ = re.match(r"\s*([A-Za-z][A-Za-z0-9 ,]*?)'s\b", str(tr.get("why", "")))
                if m_ and _sections.section_of(m_.group(1)) != os.environ.get("CM_SECTION"):
                    continue
                t0 = float(tr.get("time", -99))
                fn = [r for r in fm if abs(float(r[0]) - t0) < 0.12 and len(r) > 9 and r[9] == 1]
                if not fn:
                    continue
                pc = int(fn[0][2]) % 12
                ks = [k for k in range(len(mo)) if abs(float(mo[k][0]) - float(fn[0][0])) < 0.12 and int(mo[k][2]) % 12 == pc]
                if ks:
                    trills.append(dict(tr, time=float(mo[ks[0]][0]), _k=ks[0]))
    # (a trill the score writes out note by note -- a quick alternation between two notes a step apart, held as one
    # note by the conductor's trills_to_holds -- plays as a trill too, when the lead is on it; user, Dec 11, Ride Upper
    # Winds 0:56, every woodwind's written F / F-sharp: "I think this held note is a trill")
    for k, w in enumerate(warped):
        if w.get("written_trill") and float(mo[k][1]) - float(mo[k][0]) >= 0.6:
            trills.append({"time": float(mo[k][0]), "_k": k, "why": "written-out trill"})
    for tr in trills:
        if "_k" in tr:
            ks = [tr["_k"]]
        elif "score_start" in tr and not tr.get("_k"):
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
        if "trill_start" in tr:
            # (11th field: when the trilling itself begins, audio seconds, for a note held plain before it trills --
            # Arabesque 0:14.5; user, Dec 8: "the trill part doesn't start until 0:16.5")
            while len(mo[k]) < 11:
                mo[k].append(0)
            mo[k][10] = round(float(tr["trill_start"]), 4)
