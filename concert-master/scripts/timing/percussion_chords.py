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
    prev_d, prev_keys, n_dd = None, set(), 0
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
        # (two different chords in a row, a sixteenth apart or less, both with the bass drum on D: the second drops the D and plays
        # its other drum alone -- user, Dec 15, Ride 1:36, D F into D J at sixteenth speed, "really hard"; "let's do that")
        lead = int(r[6]) - 20 if len(r) > 6 and 20 <= int(r[6] or 0) < 24 else None
        keys = ({lead} if lead is not None else set()) | {int(x) for x in lanes}
        t = float(r[0])
        if lanes and lead is not None and 0 in keys and prev_d is not None and 0 < t - prev_d <= 0.2 and keys != prev_keys:
            if lead == 0:
                lead = int(lanes[0])
                r[2] = 60 + 3 * lead
                r[6] = 20 + lead
                lanes = [x for x in lanes[1:] if int(x) != lead]
            else:
                lanes = [x for x in lanes if int(x) != 0]
            n_dd += 1
            keys = set()
        prev_d = t if (len(keys) > 1 and 0 in keys) else None
        prev_keys = keys
        for lane in lanes:
            m = int(r[2])
            hits.append([round(float(r[0]), 4), m + 7, m - 5, 0, None, int(lane)])
    ns["chord_hits"] = hits
    if hits or n_rolls:
        print(f"    -> percussion chords: {len(hits)}, rolls: {n_rolls}, back-to-back bass drum chords thinned: {n_dd}")
