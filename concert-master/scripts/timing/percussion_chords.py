"""Percussion charts: two drums struck together are a two-key chord (user, Dec 9: "totally fine with percussion chords
(DF) if both instruments hit at once"; "if a drum hits in the middle of a pattern (say bass drum), it can get that hit on
a chord"). The second drum's key rides on the lead note ('chord_lane', from the transcribed parts) and becomes an
ensemble chord hit with that key fixed; the band's own chord hits don't apply to a percussion chart.
"""
import os


def run(ns):
    if os.environ.get("CM_SECTION") != "percussion":
        return
    mo, warped = ns.get("melody_out"), ns.get("warped")
    if not isinstance(mo, list) or not isinstance(warped, list) or len(mo) != len(warped):
        return
    hits = []
    n_rolls = 0
    for r, w in zip(mo, warped):
        # (a roll: its other key rides in the 12th field, 1 + key; the note keeps its length -- audio-engine setupRolls)
        rl = w.get("roll_lane")
        if rl is not None:
            while len(r) < 11:
                r.append(0)
            if len(r) == 11:
                r.append(int(rl) + 1)
            else:
                r[11] = int(rl) + 1
            n_rolls += 1
            continue
        if w.get("roll_hold"):
            # (a roll too short to roll, or a one-note mallet roll: held -- the 9th field 2 forces the hold, letting go
            # 0.1s before the next note)
            while len(r) < 9:
                r.append(0)
            r[8] = 2
        lanes = list(w.get("chord_lanes") or []) or ([w["chord_lane"]] if w.get("chord_lane") is not None else [])
        for lane in lanes:
            m = int(r[2])
            hits.append([round(float(r[0]), 4), m + 7, m - 5, 0, None, int(lane)])
    ns["chord_hits"] = hits
    if hits or n_rolls:
        print(f"    -> percussion chords: {len(hits)}, rolls: {n_rolls}")
