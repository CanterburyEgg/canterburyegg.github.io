"""Percussion: a steady written pulse on one instrument (6+ notes in a row, evenly spaced in the score) is evenly spaced
in the game too -- fitted to where the recording puts it (a straight line through the run), so the notes stop wobbling
around the beat (user, Dec 10, Sevens 1:52, the xylophone's quarters: "this section is DEFINITELY off beat"; they
landed up to 0.07s either side of the beat, gaps 0.40-0.56s).
"""
import os

MIN_RUN = 6
MAX_MOVE = 0.12


def _who(w):
    return (w.get("staff"), w.get("drum") if w.get("staff") == "Drums" else None)


def run(ns):
    if os.environ.get("CM_SECTION") != "percussion":
        return
    mo, warped = ns.get("melody_out"), ns.get("warped")
    if not isinstance(mo, list) or not isinstance(warped, list) or len(mo) != len(warped) or not mo:
        return
    moved = runs = 0
    i = 0
    while i < len(mo):
        j = i
        while j + 1 < len(mo) and _who(warped[j + 1]) == _who(warped[i]) and "score_start" in warped[j + 1]:
            if j > i:
                g0 = warped[i + 1]["score_start"] - warped[i]["score_start"]
                g = warped[j + 1]["score_start"] - warped[j]["score_start"]
                if abs(g - g0) > 0.02:
                    break
            j += 1
        n = j - i + 1
        if n >= MIN_RUN and warped[i + 1]["score_start"] - warped[i]["score_start"] > 0.05:
            xs = [warped[k]["score_start"] for k in range(i, j + 1)]
            ts = [float(mo[k][0]) for k in range(i, j + 1)]
            mx, mt = sum(xs) / n, sum(ts) / n
            b = sum((x - mx) * (t - mt) for x, t in zip(xs, ts)) / (sum((x - mx) ** 2 for x in xs) or 1)
            fit = [mt + b * (x - mx) for x in xs]
            if b > 0 and max(abs(f - t) for f, t in zip(fit, ts)) <= MAX_MOVE:
                runs += 1
                for k, f in zip(range(i, j + 1), fit):
                    d = f - float(mo[k][0])
                    if abs(d) > 1e-4:
                        mo[k][0] = round(f, 4)
                        mo[k][1] = round(float(mo[k][1]) + d, 4)
                        moved += 1
            i = j + 1
            continue
        i += 1
    if runs:
        print(f"    -> percussion steady pulse: {runs} runs, {moved} notes evened")
