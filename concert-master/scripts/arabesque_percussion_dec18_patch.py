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

# 0:52 (m.11): the roll stops half a second before the flute comes back in (0:53.12)
if on("m11"):
    setn(49.687, 60, end=52.62)

# 1:09-1:36 (m.15-26): the tambourine's pattern merged into the hand drums' groove where it fits -- its eighths that
# fall between the groove's notes (beats 2, 3-and, 4-and), on F; its sixteenths are left out so it stays playable
# (user, Dec 18: "it feels really empty without it. Any way to merge the two lines and still be playable?")
if on("tamb"):
    for b in range(15, 27):
        for six in ([4, 10, 14] if b < 26 else [4, 10]):
            t = at(b, six)
            perc(t, t + 0.1, 65, "F")

# 1:38 and 1:40 (m.27-28): the tambourine's roll on beat 4, F and J, into the next bar
if on("rolls"):
    for b in (27, 28):
        t0, t1 = at(b, 12), at(b, 16) - 0.03
        perc(t0, t1, 65, "F", roll=3)

# 2:15 on (and wherever it comes): the darabuka's quick D then D with the J on top is D, F J -- the repeated low hit
# moves to F under the chord (user, Dec 18: "the D DJ K quick pattern is tough because of the repeated D")
if on("dfj"):
    seq = sorted(rows, key=lambda r: r[0][0])
    chords = {round(h[0], 3): h for h in d.get("chordHits", [])}
    n = 0
    for k in range(1, len(seq)):
        m, p = seq[k][0], seq[k - 1][0]
        h = chords.get(round(m[0], 3))
        if len(m) > 6 and m[6] == 20 and len(p) > 6 and p[6] == 20 and 0.02 < m[0] - p[0] <= 0.16 and h and len(h) > 5 and h[5] == 2:
            m[6] = 21
            n += 1
    print("D DJ -> D FJ:", n)

rows.sort(key=lambda r: (r[0][0], r[0][2]))
d["melodyNotes"] = [r[0] for r in rows]
d["beatLevels"] = [r[1] for r in rows]
d["layoutTimes"] = [r[2] for r in rows]
d["layoutEnds"] = [r[3] for r in rows]
open(dst, "w").write(json.dumps(d, separators=(",", ":")))
print(len(M), "->", len(rows))
