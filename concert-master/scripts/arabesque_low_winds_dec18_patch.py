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
KEYS = json.load(open(sys.argv[4])) if len(sys.argv) > 4 else None  # (the chart's current keys, [time, lane, type, midi])

# 2:08 (m.40): the run's first note is a sixteenth, not a held trill (so the five-note climb takes S D F J K)
if on("m40"):
    r = find(128.0464, 36)
    r[0][8] = 0
    r[0][9] = 0

# 2:50 / 3:00 / 3:09 / 3:19 (m.58-73): the four statements play the same notes, so they take the same keys -- the
# first statement's (user, Dec 18: "these four sections ... all sound exactly the same to me")
if on("statements") and KEYS:
    def stmt(a, b):
        return [k for k in KEYS if a <= k[0] < b]
    s1 = stmt(170.4, 179.5)
    for a, b, skip in [(179.8, 188.9, 0), (189.2, 198.4, 0), (198.4, 207.5, 1)]:
        sn = stmt(a, b)[skip:]
        assert len(sn) == len(s1), (a, len(sn))
        for k1, kn in zip(s1, sn):
            assert k1[3] % 12 == kn[3] % 12, (k1, kn)
            setn(kn[0], kn[3], pin="DFJKSL"[k1[1]], )
    for k1 in s1:
        setn(k1[0], k1[3], pin="DFJKSL"[k1[1]])

# 4:29 (m.101): the first syncopated figure spaced like the ones after it (it came out uneven)
if on("m101"):
    for t0, t1 in [(268.77, 268.75), (269.13, 269.04), (269.40, 269.33), (269.61, 269.47), (269.83, 269.76), (270.08, 270.05)]:
        r = find(t0, 48)
        setn(r[0][0], 48, start=t1, end=t1 + 0.12, pin="J")
    setn(268.46, 48, pin="J")  # (on J like the later figures, and the D after on F like theirs)
    setn(270.49, 50, pin="F")

# 5:12 (m.115) and 5:34 (m.122): the quarter B-flat and the eighth C held like the notes around them
if on("holds"):
    setn(312.549, 46, end=313.035, hold=True)
    setn(334.58, 48, end=335.045, hold=True)

rows.sort(key=lambda r: (r[0][0], r[0][2]))
d["melodyNotes"] = [r[0] for r in rows]
d["beatLevels"] = [r[1] for r in rows]
d["layoutTimes"] = [r[2] for r in rows]
d["layoutEnds"] = [r[3] for r in rows]
open(dst, "w").write(json.dumps(d, separators=(",", ":")))
print(len(M), "->", len(rows))
