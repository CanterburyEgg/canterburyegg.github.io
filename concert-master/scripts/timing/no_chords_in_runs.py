"""No chords in the middle of a run (section charts): where two lead notes start together and a lead note comes within
0.3s before or after them, only the one that carries the line stays -- the pitch closest to the notes on either side.
It happens where the lead hands over from one part to another on a shared note (Mercury Low Winds 0:07.85, the bass
clarinet's run landing on E while the contrabassoon's low A-flat starts; user, Dec 22: "why is there another chord in
the middle of a run??? how do we not have a rule that stops that yet"). Percussion keeps its chords.
"""
import os

RUN = 0.3
SAME = 0.03


def run(ns):
    sec = os.environ.get("CM_SECTION")
    if not sec or sec == "percussion" or os.environ.get("CM_CHORDS_IN_RUNS"):
        return
    mo, warped = ns.get("melody_out"), ns.get("warped")
    if not isinstance(mo, list) or len(mo) < 3:
        return
    paired = isinstance(warped, list) and len(warped) == len(mo)
    order = sorted(range(len(mo)), key=lambda k: float(mo[k][0]))
    drop = set()
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and float(mo[order[j + 1]][0]) - float(mo[order[i]][0]) < SAME:
            j += 1
        if j > i:
            grp = order[i:j + 1]
            t = float(mo[grp[0]][0])
            prev = next((order[q] for q in range(i - 1, -1, -1) if order[q] not in drop), None)
            nxt = order[j + 1] if j + 1 < len(order) else None
            near_p = prev is not None and t - float(mo[prev][0]) < RUN
            near_n = nxt is not None and float(mo[nxt][0]) - t < RUN
            if near_p or near_n:
                ref = [int(mo[x][2]) for x, ok in ((prev, near_p), (nxt, near_n)) if ok]

                def cost(k):
                    return sum(abs(int(mo[k][2]) - m) for m in ref)
                keep = min(grp, key=lambda k: (cost(k), -int(mo[k][2])))
                drop.update(k for k in grp if k != keep)
        i = j + 1
    if not drop:
        return
    for k in sorted(drop, reverse=True):
        del mo[k]
        if paired:
            del warped[k]
    print(f"    -> chords inside runs: {len(drop)} extra notes dropped")
