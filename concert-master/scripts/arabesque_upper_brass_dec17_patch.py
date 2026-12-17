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


# 1:41, 2:07, 4:24 (m.29-30, 39-40, 98-99): the horns play straight half/quarter rhythms with the low winds and low
# brass (official score), not the transcription's quintuplets -- the bassoon line, an octave up
remove_window(101.3, 105.9)
line([(101.38, 1.09, 65), (102.54, 0.55, 67), (103.09, 0.55, 65), (103.61, 0.55, 64), (104.21, 0.55, 65), (104.81, 0.55, 67), (105.37, 0.27, 72)], True)
remove_window(124.5, 129.1)
line([(124.56, 1.09, 65), (125.72, 0.55, 67), (126.28, 0.55, 65), (126.86, 0.55, 64), (127.45, 0.55, 65), (128.05, 0.55, 67), (128.67, 0.27, 72)], True)
remove_window(263.6, 268.3)
line([(263.71, 1.09, 67), (264.95, 0.55, 69), (265.55, 0.55, 67), (266.11, 0.55, 66), (266.62, 0.55, 67), (267.28, 0.55, 69), (267.87, 0.27, 74)], True)

# 2:26 (m.48): the trumpets' accented line, not the horns' hold (an octave down, in the horns' range)
remove_window(145.3, 147.6)
line([(145.31, 0.27, 65), (145.60, 0.27, 65), (145.89, 0.14, 65), (146.03, 0.14, 65), (146.18, 0.27, 65), (146.46, 0.55, 65), (147.04, 0.55, 68)])

# 2:32 (m.50-51): the holds sat ~0.4s late; on the recording's attacks (UW's approved m.51 downbeat, 2:33.52)
setn(152.771, 70, start=152.34, end=153.50)
setn(153.914, 68, start=153.52, end=154.72)
setn(154.595, 70, start=154.74, end=155.37)
setn(155.616, 72, start=155.38, end=155.94)

# 3:09 (m.66-67): the trumpets' line (not doubled; trombones and baritone double the horns), an octave down
remove_window(188.95, 193.6)
line([(188.98, 0.82, 60), (189.84, 0.14, 61), (189.99, 0.14, 64), (190.13, 0.27, 65), (190.43, 0.27, 67), (190.74, 0.27, 65),
      (191.04, 0.27, 64), (191.35, 0.55, 64), (191.95, 0.55, 65), (192.54, 0.14, 67), (192.68, 0.14, 68), (192.82, 0.14, 67),
      (192.97, 0.14, 65), (193.12, 0.55, 67)])

# 3:42 (m.80-81): quarter, two eighths, two eighths, quarter -- on the recording's attacks; m.81 as the trumpets play it
setn(221.82, 69, start=221.92)
setn(222.32, 66, start=222.24)
setn(223.00, 63, start=222.82)
setn(223.23, 66, start=223.12)
remove_window(223.6, 225.9)
line([(223.69, 0.22, 62), (223.91, 0.55, 63), (224.55, 0.27, 60), (224.90, 0.45, 62), (225.38, 0.50, 58)])

# 4:48 (m.108): dotted half, quarter -- the D C F under the held G aren't in any brass part
remove(288.202, 62)
remove(288.623, 60)
remove(289.038, 65)
setn(286.941, 67, end=288.80, hold=True)
add(288.83, 289.40, 65)
# 4:53 (m.110): the horns' held B-flat into m.111 (no gap)
add(292.60, 294.68, 70, hold=True)

# 5:03 (m.112): the top of the rip is held, as in the main chart
setn(303.264, 72, end=303.78, hold=True)

# 5:07 (m.113): four sixteenths on beat 4 (not a G then thirty-seconds)
remove(307.27, 67)
for t0, t1, midi in [(307.705, 307.24, 58), (307.823, 307.475, 60), (307.941, 307.71, 62), (308.059, 307.945, 63)]:
    setn(t0, midi, start=t1, end=t1 + 0.2)
for t, midi, key in [(307.24, 58, "S"), (307.475, 60, "D"), (307.71, 62, "F"), (307.945, 63, "J")]:
    setn(t, midi, pin=key)
  # (the rip up from the B-flat: S D F J into the G on K)

# 5:09 (m.114): G F then E-flat on beat 2; the F hold after it is trumpet 1's
remove(309.578, 65)
setn(309.293, 63, end=310.10, hold=True)

# 4:15 (m.94): G A G turn then G-flat, E-flat down and back up -- the G-flat steps down to D, the E-flat dips to S
# (the bottom of a turn), not F J F K; the A G A G F E-flat D after it as Upper Winds plays it (K L K, walking down to D)
for t, midi, key in [(254.68, 81, "F"), (254.96, 82, "J"), (257.03, 79, "K"), (257.12, 81, "L"), (257.18, 79, "K"), (257.28, 77, "J"), (257.54, 75, "F"), (257.87, 74, "D"), (255.25, 79, "F"), (255.54, 79, "F"), (255.62, 81, "J"), (255.73, 79, "F"), (255.80, 78, "D"), (256.10, 75, "S"), (256.43, 78, "D"), (256.59, 79, "F"), (256.70, 81, "J")]:
    setn(t, midi, pin=key)

# the end (m.126): A B-flat A G-flat A, marcato -- taps, the last A held
for t, midi, key in [(345.083, 69, "F"), (345.652, 70, "J"), (346.256, 69, "F"), (346.848, 66, "D")]:
    setn(t, midi, end=t + 0.3, hold=False, pin=key)
setn(347.51, 69, pin="F")

rows.sort(key=lambda r: (r[0][0], r[0][2]))
d["melodyNotes"] = [r[0] for r in rows]
d["beatLevels"] = [r[1] for r in rows]
d["layoutTimes"] = [r[2] for r in rows]
d["layoutEnds"] = [r[3] for r in rows]
open(dst, "w").write(json.dumps(d, separators=(",", ":")))
print(len(M), "->", len(rows))
