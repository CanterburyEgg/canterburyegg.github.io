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

# 0:30-0:49: the held C from 0:30 carries through the flute solo -- no new attack at 0:34 (user, Dec 17: "there wasn't a
# new attack at 0:34, where the chart has one"); the F at 0:49 holds its full length too, and as a new note takes the
# key above the C (the C on F, the F on its pinned J)
if on("drone"):
    remove(34.1914, 36)
    # (the opening C on the same key as the 0:30 one, held through the solo to the percussion hit at 0:27.85 -- user,
    # Dec 18: "the holds should end exactly at the percussion hit")
    setn(0.4644, 36, end=16.48, hold=True, pin="F")
    # (three holds through the flute solo, as heard: the low end swells again at 0:16.5 and from the percussion's roll
    # at 0:25.1, the last ending on its hit at 0:27.85 -- user, Dec 18: "all three of the holds during the flute break")
    add(16.50, 25.11, 36, hold=True, pin="F")
    add(25.13, 27.85, 36, hold=True, pin="F")
    setn(30.0961, 36, end=49.18, hold=True, pin="F")
    setn(49.1972, 41, end=68.79, hold=True)

# 1:14-1:31: every figure's fourth note (the C after the two F's) is held, as the later ones are
if on("fourths"):
    seq = sorted(rows, key=lambda r: r[0][0])
    for k in range(2, len(seq) - 1):
        m = seq[k][0]
        if 60 < m[0] < 93 and m[2] == 36 and seq[k - 1][0][2] == 41 and seq[k - 2][0][2] == 41:
            nxt = seq[k + 1][0][0]
            setn(m[0], 36, end=max(m[1], min(m[0] + 0.55, nxt - 0.015)), hold=True)

# 1:30 (m.24): the bass clarinet and tuba ostinato carries on (C F . F C . F), not the bassoons' line blended in
if on("m24"):
    remove_window(89.95, 92.2)
    line([(90.02, 0.27, 36), (90.30, 0.27, 41), (90.87, 0.27, 41), (91.14, 0.55, 36), (91.70, 0.27, 41)])
    setn(91.14, 36, hold=True)

# 1:44 (m.30): the tuba's four sixteenths on beat 3 land straight on beat 4 (official score) -- no wait before it
if on("m30"):
    for t0, t1, midi in [(104.9426, 104.95, 37), (105.0703, 105.09, 39), (105.1397, 105.23, 43)]:
        setn(t0, midi, start=t1, end=t1 + 0.1)

# 2:50 (m.58): the second statement on the same keys as the main chart's (F J K J F J F D J), no ghost L
if on("m58"):
    for t, key in [(172.831, "F"), (172.9922, "J"), (173.1416, "K"), (173.4404, "J"), (173.7384, "F"), (173.8378, "J"),
                   (173.9372, "F"), (174.0357, "D"), (174.337, "J")]:
        r = find(t, [x[0][2] for x in rows if abs(x[0][0] - t) < 0.01][0])
        setn(t, r[0][2], pin=key)

# 3:27-3:31 (m.73-75): the low winds re-strike the C on m.74's downbeat, then the same beats as the second time
# through (m.76-77, 3:32-3:36): four F's, the last held, then C C F, all held -- on the recording's attacks
if on("m74"):
    setn(207.16, 48, end=207.66, hold=True)
    add(207.70, 208.23, 48, hold=True)
    for t0, t1, midi, h in [(208.2714, 208.25, 53, False), (208.70, 208.55, 53, False), (209.42, 209.11, 53, False),
                            (209.70, 209.41, 53, True), (209.98, 209.94, 48, True), (210.54, 210.50, 48, True),
                            (211.13, 211.10, 53, True)]:
        r = find(t0, midi, tol=0.05)
        ln = 0.5 if h else 0.25
        setn(r[0][0], midi, start=t1, end=t1 + ln, hold=h)

# 3:35 (m.77): the last two quarters on the recording's attacks, as in Upper Brass
if on("m77"):
    setn(214.9587, 48, start=215.05, end=215.58)
    setn(215.4928, 53, start=215.60)

# 3:58 (m.87): no trill in the low winds (only the upper woodwinds and xylophone trill)
if on("m87"):
    r = find(239.1423, 50)
    r[0][9] = 0
    setn(239.1423, 50, start=239.08)  # (and on the attack, with Upper Brass)

# 5:31 (m.122): the bass clarinet's held C, then D C on beat 4 -- not the trombones' notes
if on("m122"):
    remove_window(331.5, 335.0)
    line([(331.77, 2.2, 48), (334.05, 0.5, 50), (334.58, 0.45, 48)], True)

# 5:34 (m.123): the walk -- quarter, quarter, quarter, two eighths (tenor and bari saxes, trombones) -- into the E-flat
if on("m123"):
    remove_window(335.0, 338.4)
    d["chordHits"] = [h for h in d.get("chordHits", []) if not (335.0 <= h[0] < 338.4)]
    line([(335.06, 1.13, 55), (336.28, 0.57, 54), (336.88, 0.57, 55), (337.39, 0.5, 57), (337.91, 0.55, 58)])

rows.sort(key=lambda r: (r[0][0], r[0][2]))
d["melodyNotes"] = [r[0] for r in rows]
d["beatLevels"] = [r[1] for r in rows]
d["layoutTimes"] = [r[2] for r in rows]
d["layoutEnds"] = [r[3] for r in rows]
open(dst, "w").write(json.dumps(d, separators=(",", ":")))
print(len(M), "->", len(rows))
