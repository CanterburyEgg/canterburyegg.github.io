"""Patch the Arabesque Upper Brass sidecar for the user's Dec 17 playthrough notes (official score + audio onsets)."""
import json
import sys

src, dst = sys.argv[1], sys.argv[2]
d = json.load(open(src))
M, BL, LT, LE = d["melodyNotes"], d["beatLevels"], d["layoutTimes"], d["layoutEnds"]
rows = [[M[i], BL[i], LT[i], LE[i]] for i in range(len(M))]


def find(t, midi, tol=0.03):
    hit = [r for r in rows if abs(r[0][0] - t) < tol and r[0][2] == midi]
    assert len(hit) == 1, (t, midi, len(hit))
    return hit[0]


def remove_window(a, b):
    global rows
    gone = [(round(r[0][0], 3), r[0][2]) for r in rows if a <= r[0][0] < b]
    rows = [r for r in rows if not (a <= r[0][0] < b)]
    return gone


def remove(t, midi):
    r = find(t, midi)
    rows.remove(r)


def add(t, end, midi, hold=False, pin=None, like=None):
    ref = like or min(rows, key=lambda r: abs(r[0][0] - t))
    m = [round(t, 4), round(end, 4), midi, 0.836, 1, ref[0][5] if len(ref[0]) > 5 else 0.0, 0, 0, 1 if hold else 0]
    if pin is not None:
        m[6] = 20 + "DFJKSL".index(pin)
    rows.append([m, ref[1], round(t, 4), round(end, 4)])


def setn(t, midi, start=None, end=None, hold=None, pin=None):
    r = find(t, midi)
    m = r[0]
    while len(m) < 9:
        m.append(0)
    if start is not None:
        ln = m[1] - m[0]
        m[0] = round(start, 4)
        m[1] = round(start + ln, 4)
    if end is not None:
        m[1] = round(end, 4)
    if hold is not None:
        m[8] = 1 if hold else 0
    if pin is not None:
        m[6] = 20 + "DFJKSL".index(pin)
    r[2], r[3] = m[0], m[1]


def line(notes, hold_first=False):
    for k, (t, ln, midi) in enumerate(notes):
        nxt = notes[k + 1][0] if k + 1 < len(notes) else t + ln + 1
        add(t, min(t + ln, nxt - 0.015), midi, hold=(hold_first and k == 0))


GROUPS = set(sys.argv[3].split(",")) if len(sys.argv) > 3 else None
on = lambda g: GROUPS is None or g in GROUPS
BARS = {int(k): v for k, v in json.load(open("/tmp/bars.json")).items()}


def at(bar, six):
    s, e = BARS[bar]
    return s + (e - s) * six / 16


def perc(t, end, midi, key, roll=None):
    ref = min(rows, key=lambda r: abs(r[0][0] - t))
    m = [round(t, 4), round(end, 4), midi, 0.818, 1, 0.0, 20 + "DFJK".index(key), 0, 0, 0, 0, roll or 0]
    rows.append([m, ref[1], round(t, 4), round(end, 4)])


# 0:28 (m.6): the tambourine's last note is a tap, not a hold (user, Dec 18: "this J should be a tap")
if on("m6"):
    setn(27.8539, 66, end=27.95)

# 1:04.5 (m.14): the roll only comes in audibly at 1:04.5 -- it starts there (by ear), still ending on the timpani
if on("m14"):
    r = min(rows, key=lambda r: abs(r[0][0] - 62.57))
    ln_end = r[0][1]
    r[0][0] = 64.5
    r[2] = 64.5

# 2:29-2:36 (m.50-51): the bar line into the break sits at 2:33.52 in the recording (the other sections' approved
# downbeat), not 2:33.91 -- the score's clock runs 0.4s late there, so m.50 and m.51 are laid back onto the right
# downbeats (user, Dec 18, 2:31: "the timing is off. I think it's not finding the down beats properly")
if on("m50"):
    def remap(t):
        if 149.95 <= t < 153.91:
            return 149.95 + (t - 149.95) * (153.52 - 149.95) / (153.91 - 149.95)
        if 153.91 <= t < 155.96:
            return 153.52 + (t - 153.91) * (155.96 - 153.52) / (155.96 - 153.91)
        return t
    for r in rows:
        r[0][0] = round(remap(r[0][0]), 4)
        r[0][1] = round(max(r[0][0] + 0.04, remap(r[0][1])), 4)
        r[2], r[3] = r[0][0], r[0][1]
    for key in ("chordHits", "chordNotes"):
        for h in d.get(key, []):
            h[0] = round(remap(h[0]), 4)
            if key == "chordNotes" and len(h) > 1:
                h[1] = round(remap(h[1]), 4)

# 2:33.5 / 2:36 (m.51-52): the bells play in pairs, 2+2, all through the break; the cymbal roll had taken the first
# note of a pair at each bar line (a roll tied over from the bar before isn't struck again) -- the bells' note goes back,
# on its own: the bass drum only chords with the unpitched drums, never under the bells (user, Dec 18: "do the bells
# really not consistently play 2+2?"; "the bass drum should only chord with unpitched drums")
if on("pairs"):
    for t0, midi, chord in [(153.5245, 79, False), (155.959, 80, False)]:
        r = min(rows, key=lambda r: abs(r[0][0] - t0))
        assert abs(r[0][0] - t0) < 0.01, r[0][0]
        t = r[0][0]
        r[0][:] = [t, round(t + 0.12, 4), midi, 0.727, 1, r[0][5]]
        r[3] = r[0][1]
        if chord:
            d.setdefault("chordHits", []).append([t, midi, 60, 0, None, 0])

# 0:52 (m.11): the roll stops half a second before the flute comes back in (0:53.12)
if on("m11"):
    setn(49.687, 60, end=52.62)

def mallet(t, end, midi):
    ref = min(rows, key=lambda r: abs(r[0][0] - t))
    m = [round(t, 4), round(end, 4), midi, 0.727, 1, 0.0]
    rows.append([m, ref[1], round(t, 4), round(end, 4)])


# 3:57 (m.87): the eighths evenly spaced, as written (the first four came out uneven)
if on("m87"):
    T = [237.7839, 238.1681, 238.4109, 238.7766, 239.0842, 239.3836, 239.6708]
    for k, t0 in enumerate(T[1:-1], 1):
        to = T[0] + (T[-1] - T[0]) * k / 6
        for r in rows:
            if abs(r[0][0] - t0) < 0.003:
                ln = r[0][1] - r[0][0]
                old = r[0][0]
                r[0][0] = round(to, 4); r[0][1] = round(to + ln, 4); r[2], r[3] = r[0][0], r[0][1]
                for h in d.get("chordHits", []):
                    if abs(h[0] - old) < 0.003:
                        h[0] = round(to, 4)

# 4:18 (m.97): the darabuka's held slap is half as long, then struck again at 4:18.51 (by ear)
if on("m97"):
    r = find(257.8692, 66)
    setn(257.8692, 66, end=258.45)
    perc(258.51, 258.61, 66, "J")

# 4:57 (m.111): the timpani's note dies away by 4:57.5 -- not a long roll (by ear)
if on("m111"):
    r = min(rows, key=lambda r: abs(r[0][0] - 296.80) + (0 if r[0][2] == 53 else 9))
    r[0][1] = 297.55
    r[3] = 297.55

# 5:05-5:08 (m.113): the bells take the line from 5:04.4 -- the timpani's note there isn't a roll (user, Dec 18: "I can
# hop to the bells here, the hold isn't a roll so it's meaningless mostly")
if on("m113"):
    remove(304.4136, 63)
    d["chordHits"] = [h for h in d.get("chordHits", []) if abs(h[0] - 304.41) > 0.03]
    d["chordNotes"] = [h for h in d.get("chordNotes", []) if abs(h[0] - 304.41) > 0.03]
    for t, end, midi in [(304.41, 305.80, 81), (305.84, 306.30, 74), (306.33, 306.78, 74), (306.81, 307.0, 74),
                         (307.03, 307.24, 75), (307.27, 307.67, 74), (307.70, 308.15, 72)]:
        mallet(t, end, midi)

# 5:15 (m.115): the bells fill the gap after the cymbal's roll and its hit, up to the timpani at 5:16.16
if on("m115"):
    for t, end, midi, key in [(315.37, 315.65, 79, "J"), (315.68, 315.89, 78, "F"), (315.92, 316.13, 75, "D")]:
        mallet(t, end, midi)
        setn(t, midi, pin=key)  # (stepping down from the cymbal's K)

rows.sort(key=lambda r: (r[0][0], r[0][2]))
d["melodyNotes"] = [r[0] for r in rows]
d["beatLevels"] = [r[1] for r in rows]
d["layoutTimes"] = [r[2] for r in rows]
d["layoutEnds"] = [r[3] for r in rows]
open(dst, "w").write(json.dumps(d, separators=(",", ":")))
print(len(M), "->", len(rows))
