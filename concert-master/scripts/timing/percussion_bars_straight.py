"""Percussion: the drums keep a straight tempo inside each bar. The recording's alignment wobbles within a bar (a note
0.1s late here, a pair squeezed there), which reads as an uneven pattern; so each bar's notes are laid on a straight line
through where the bar's notes land (a least-squares fit of audio time against score time), as long as no note moves
more than MAX_MOVE. User, Dec 18, Arabesque Percussion 2:19: "can you check the timing of this D? it doesn't match the
other patterns"; 2:21: "this JFJ. Doesn't look even."
"""
import os

MAX_MOVE = 0.15


def run(ns):
    if os.environ.get("CM_SECTION") != "percussion":
        return
    mo, warped = ns.get("melody_out"), ns.get("warped")
    if not isinstance(mo, list) or not isinstance(warped, list) or len(mo) != len(warped) or not mo:
        return
    try:
        import meter_grid
        bars = [(float(g[0]), float(g[1])) for g in meter_grid.grid()]
    except Exception:
        bars = []
    if not bars:
        return
    moved = fitted = 0
    for s0, s1 in bars:
        idx = [k for k in range(len(mo)) if "score_start" in warped[k] and s0 - 0.01 <= float(warped[k]["score_start"]) < s1 - 0.01]
        if len(idx) < 3:
            continue
        xs = [float(warped[k]["score_start"]) for k in idx]
        ts = [float(mo[k][0]) for k in idx]
        n = len(idx)
        mx, mt = sum(xs) / n, sum(ts) / n
        var = sum((x - mx) ** 2 for x in xs)
        if var < 1e-6:
            continue
        b = sum((x - mx) * (t - mt) for x, t in zip(xs, ts)) / var
        fit = [mt + b * (x - mx) for x in xs]
        if b <= 0 or max(abs(f - t) for f, t in zip(fit, ts)) > MAX_MOVE:
            continue
        fitted += 1
        for k, f in zip(idx, fit):
            d = f - float(mo[k][0])
            if abs(d) > 1e-4:
                mo[k][0] = round(f, 4)
                mo[k][1] = round(float(mo[k][1]) + d, 4)
                moved += 1
    if moved:
        print(f"    -> percussion bars kept straight: {moved} notes in {fitted} bars")
