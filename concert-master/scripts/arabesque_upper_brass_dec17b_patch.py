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

# 2:01 (m.37): the turn G A-flat G F, evenly spaced where it's heard
if on("m37"):
    # (by ear: the user's taps, three passes, put the turn at 2:01.71-2:02.01; spaced exactly evenly between those, as
    # written -- the transcription read the trumpets' bar a sixteenth long, so the turn drifted ~0.12s late)
    for t0, t1, midi in [(121.8467, 121.709, 67), (121.94, 121.808, 68), (122.04, 121.908, 67), (122.12, 122.007, 65)]:
        setn(t0, midi, start=t1, end=t1 + 0.085)

# 2:37-2:41 (m.52-53): the trumpets' line, as the main chart plays it -- B-flat on beat 3 (not half a beat later), C, then
# the D-flat scream on top of the held C, on the main chart's keys D F (+K)
if on("m52"):
    setn(157.532, 70, start=157.14, end=158.29, pin="D")
    setn(158.3137, 72, pin="F")
    # (the scream joins the held C as a second key, it doesn't replace it -- user, Dec 17: "the scream should JOIN the
    # chord, not replace it")
    d.setdefault("chordNotes", []).append([159.56, 160.79, 85])

# 3:35 (m.77): the horns' quarters on the recording's attacks (3:35.05, 3:35.60), not early
if on("m77"):
    setn(214.96, 60, start=215.05, end=215.58)
    setn(215.49, 65, start=215.60)

# 3:48.4 (m.83): the horns come back in on a held C (no rest: the score has them holding through m.82 into it)
if on("m83"):
    add(228.43, 229.49, 60, hold=True, pin="D")
    # (the trumpets' A B-flat swaps after it move up a key, A on F and B-flat on J, so the held C below them has D)
    for r in list(rows):
        m = r[0]
        if 229.4 <= m[0] < 238.5 and m[2] in (69, 70):
            setn(m[0], m[2], pin="F" if m[2] == 69 else "J")
    setn(239.08, 69, pin="D")  # (the chord after them as before: A on D, the high partner on J)

# 4:35.9 (m.103): no new note on beat 2 -- the horns hold the A from the bar line
if on("m103"):
    r = find(275.36, 69)
    setn(275.36, 69, end=276.485, hold=True)
    remove(275.90, 69)
    # (and the B-flat comes in on beat 3: two half notes -- user, Dec 17, "I hear it as two half notes")
    setn(277.04, 70, start=276.50, end=277.62)

# (keep two approved spots as they were: the engine's hold and key choices there shift with the notes added above)
if on("keep"):
    setn(266.11, 66, end=266.605, hold=True)
    setn(347.51, 69, pin="K")

rows.sort(key=lambda r: (r[0][0], r[0][2]))
d["melodyNotes"] = [r[0] for r in rows]
d["beatLevels"] = [r[1] for r in rows]
d["layoutTimes"] = [r[2] for r in rows]
d["layoutEnds"] = [r[3] for r in rows]
open(dst, "w").write(json.dumps(d, separators=(",", ":")))
print(len(M), "->", len(rows))
