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
    for r, w in zip(mo, warped):
        lane = w.get("chord_lane")
        if lane is not None:
            m = int(r[2])
            hits.append([round(float(r[0]), 4), m + 7, m - 5, 0, None, int(lane)])
    ns["chord_hits"] = hits
    if hits:
        print(f"    -> percussion chords: {len(hits)}")
