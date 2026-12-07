"""Repeated statements hold alike: when a figure of 8+ notes comes round again (same pitches, at least 2 different ones,
each gap within 25%), a note held in one statement is held in the others too, if it has room (0.3s+) -- the vote
only adds holds. It reaches notes the other hold rules can't judge, like ones restored verbatim from an approved
chart (no score lengths), so the same figure doesn't hold one way here and another way there. Arabesque 3:27.7-3:31.1
vs 3:32.3-3:35.5, the horns' F60 J65 J65 J65 J65 D60 D60 J65: the second statement held its long notes, the first
(restored) didn't. User, Dec 7: "THIS is an inconsistency. I think across this whole pattern it makes sense to be
holding." It only writes into restored notes (with real room, 0.45s+): everywhere else the other hold rules already judge each
note, and copying across statements there undid approved taps (Sevens' riff J77s).
"""

MIN_LEN = 8


def _held(row):
    return (len(row) > 8 and row[8] == 1) or float(row[1]) - float(row[0]) >= 0.56


def run(ns):
    mo, warped = ns.get("melody_out"), ns.get("warped")
    if not isinstance(mo, list) or len(mo) < 2 * MIN_LEN:
        return
    n = len(mo)
    st = [float(r[0]) for r in mo]
    ioi = [st[i + 1] - st[i] for i in range(n - 1)] + [9.0]
    pitch = [int(r[2]) for r in mo]
    added = 0
    for i in range(n - MIN_LEN):
        for j in range(i + MIN_LEN, n - MIN_LEN + 1):
            L = 0
            while j + L < n and i + L < j and pitch[i + L] == pitch[j + L] and \
                    (L == 0 or abs(ioi[i + L - 1] - ioi[j + L - 1]) <= 0.25 * max(ioi[i + L - 1], ioi[j + L - 1])):
                L += 1
            if L < MIN_LEN or len(set(pitch[i:i + L])) < 2:
                continue
            for q in range(L):
                a, b = i + q, j + q
                for src, dst in ((a, b), (b, a)):
                    if _held(mo[src]) and not _held(mo[dst]):
                        nxt = st[dst + 1] if dst + 1 < n else st[dst] + 9.0
                        room = nxt - st[dst] - 0.015
                        # (only a note with real room before the next one: 0.45s+, as the ringing rule asks -- a
                        # quick riff note copied a hold from a slower statement otherwise, Sevens 3:23 / 3:31)
                        if nxt - st[dst] < 0.45:
                            continue
                        # (...and only into notes restored verbatim from an approved chart, which carry no score lengths
                        # for the other hold rules to judge -- elsewhere those rules already decide, and copying holds
                        # between statements there broke approved spots: Sevens' riff J77s at 3:07 / 3:15 / 3:23 / 3:31,
                        # which the user hears clipped)
                        if not (warped and dst < len(warped) and "restored" in str(warped[dst].get("staff", "")).lower()):
                            continue
                        while len(mo[dst]) < 9:
                            mo[dst].append(0)
                        mo[dst][8] = 1
                        mo[dst][1] = round(max(float(mo[dst][1]), st[dst] + min(room, float(mo[src][1]) - st[src])), 4)
                        added += 1
    if added:
        print(f"    -> repeated statements hold alike: {added}")
