"""Repeated statements keep their written rhythm: when a figure comes round again note for note (same pitches, same
written rhythm, 8+ notes, with quick notes in it), each statement's notes go on the score's rhythm, laid on an even
grid fitted through where the band plays that statement -- so the tempo still follows the recording, and only the
note-by-note wander of the alignment goes. User, Dec 9, Sevens 3:28-3:43: the four statements of F F G F E-flat F ...
tapped three times came out on one even sixteenth grid (within ~15 ms), while the chart's quick notes wandered 50-90
ms; "are the F F JFDF patterns in the end at the exact same timings as the regular chart? I'm missing them in weird
places" / "yes, let's do it".

Runs before the by-ear moves and the restored notes, which still win; a statement played freely (the fit misses by a
lot: rubato) is left alone. It never changes a key: the chart lays the moved notes out at their old times.
"""
MIN_LEN = 8
MAX_MOVE = 0.12  # (a note moves at most this far)
MAX_RESID = 0.12  # (a statement whose notes sit further than this off any even grid is played freely: leave it)
MAX_RMS = 0.05
WINDOW = 1.25  # (score seconds either side of a note: the local grid)


def _fit(xs, ys):
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    if sxx <= 1e-9:
        return None
    b = sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / sxx
    return my - b * mx, b


def run(ns):
    mo, warped = ns.get("melody_out"), ns.get("warped")
    if not isinstance(mo, list) or not isinstance(warped, list) or len(mo) != len(warped) or len(mo) < 2 * MIN_LEN:
        return
    n = len(mo)
    # (the keys are laid out at the times from before this rule, so evening out a statement never re-keys it --
    # write_payload._layout_times, audio-engine.js onLayoutClock)
    for k in range(n):
        warped[k]["pre_rhythm_t"] = float(mo[k][0])
        warped[k]["pre_rhythm_e"] = float(mo[k][1])
    sc = [warped[k].get("score_start") for k in range(n)]
    pitch = [int(r[2]) for r in mo]
    fixed = [sc[k] is None or str(warped[k].get("staff", "")).lower().startswith("restored") for k in range(n)]
    # the statements: maximal runs where two places in the piece play the same pitches in the same written rhythm
    segs = set()
    for i in range(n - MIN_LEN):
        if fixed[i]:
            continue
        for j in range(i + MIN_LEN, n - MIN_LEN + 1):
            if pitch[j] != pitch[i] or fixed[j] or (i > 0 and j > 0 and pitch[i - 1] == pitch[j - 1] and not fixed[i - 1]
                                                    and not fixed[j - 1] and abs((sc[i] - sc[i - 1]) - (sc[j] - sc[j - 1])) < 0.01):
                continue  # (not the start of a maximal match)
            L = 1
            while j + L < n and i + L < j and not fixed[i + L] and not fixed[j + L] and pitch[i + L] == pitch[j + L] and \
                    abs((sc[i + L] - sc[i + L - 1]) - (sc[j + L] - sc[j + L - 1])) < 0.01:
                L += 1
            if L < MIN_LEN or len(set(pitch[i:i + L])) < 2:
                continue
            # (with quick notes in it: the wander this fixes is in quick figures)
            if not any(float(mo[k + 1][0]) - float(mo[k][0]) <= 0.2 for k in range(i, i + L - 1)):
                continue
            segs.add((i, L))
            segs.add((j, L))
    if not segs:
        return
    owner = {}
    for i, L in sorted(segs, key=lambda s: -s[1]):
        for k in range(i, i + L):
            owner.setdefault(k, (i, L))
    moved = 0
    nstat = 0
    for i, L in sorted(set(owner.values())):
        ks = [k for k in range(i, i + L) if owner[k] == (i, L)]
        if len(ks) < MIN_LEN:
            continue
        # (an even grid fitted locally, through the statement's notes within a couple of beats of each note, so a long
        # statement still follows the band's tempo as it moves)
        xs_all = {k: float(sc[k]) for k in ks}
        ys_all = {k: float(mo[k][0]) for k in ks}
        placed = {}
        for k in ks:
            win = [q for q in ks if abs(xs_all[q] - xs_all[k]) <= WINDOW]
            if len(win) < 6:
                continue
            f = _fit([xs_all[q] for q in win], [ys_all[q] for q in win])
            if f is None or f[1] <= 0:
                continue
            a, b = f
            res = [ys_all[q] - (a + b * xs_all[q]) for q in win]
            if max(abs(r) for r in res) > MAX_RESID or (sum(r * r for r in res) / len(res)) ** 0.5 > MAX_RMS:
                continue
            placed[k] = round(a + b * xs_all[k], 4)
        if placed:
            nstat += 1
        for k, t_new in placed.items():
            d = t_new - float(mo[k][0])
            if abs(d) < 0.003 or abs(d) > MAX_MOVE:
                continue
            held = len(mo[k]) > 8 and mo[k][8] == 1
            end = float(mo[k][1]) if held else float(mo[k][1]) + d
            # (key pins find a moved note by the time it had before, as for steady_lines -- Ride 3:05.77's pin off the L
            # ghost missed the note 50 ms earlier, and the ghost came back; user, Dec 9: "we eliminated the ghost note
            # tap on L at the top of this figure intentionally. Why is it back")
            ns.setdefault("steady_orig", {}).setdefault(k, float(mo[k][0]))
            mo[k][0] = t_new
            mo[k][1] = round(max(t_new + 0.04, end), 4)
            warped[k]["start"] = t_new
            warped[k]["rhythm_to"] = t_new
            moved += 1
        # (notes stay in order and don't overlap the next one)
        for k in ks:
            if k + 1 < n and float(mo[k][1]) > float(mo[k + 1][0]) - 0.015 and float(mo[k + 1][0]) > float(mo[k][0]):
                mo[k][1] = round(max(float(mo[k][0]) + 0.04, float(mo[k + 1][0]) - 0.015), 4)
    # (an end this rule changed -- moved with its note, or trimmed for the next one -- is marked, so the layout can use
    # the old one)
    for k in range(n):
        if abs(float(mo[k][1]) - warped[k]["pre_rhythm_e"]) > 1e-4:
            warped[k]["rhythm_end"] = float(mo[k][1])
    if moved:
        print(f"    -> repeated statements on their written rhythm: {moved} notes in {nstat} statements")
