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


on = lambda g: True

# 1:41, 2:07, 4:24 (m.29-30, 39-40, 98-99): the horns play straight half/quarter rhythms with the low winds and low
# brass (official score), not the transcription's quintuplets -- the bassoon line, an octave up (which of them hold is
# the engine's holdsAlikeInPhrase rule)
remove_window(101.3, 105.9)
line([(101.38, 1.09, 65), (102.54, 0.55, 67), (103.09, 0.55, 65), (103.61, 0.55, 64), (104.21, 0.55, 65), (104.81, 0.55, 67), (105.37, 0.27, 72)], True)
remove_window(124.5, 129.1)
line([(124.56, 1.09, 65), (125.72, 0.55, 67), (126.28, 0.55, 65), (126.86, 0.55, 64), (127.45, 0.55, 65), (128.05, 0.55, 67), (128.67, 0.27, 72)], True)
remove_window(263.6, 268.3)
line([(263.71, 1.09, 67), (264.95, 0.55, 69), (265.55, 0.55, 67), (266.11, 0.55, 66), (266.62, 0.55, 67), (267.28, 0.55, 69), (267.87, 0.27, 74)], True)

# 2:19.8 and 4:45: repeated notes in their written rhythm (the even_quick_figures rule, now for repeated notes too)
for t, to, midi in [(139.83, 139.772, 65), (285.13, 285.147, 60), (285.27, 285.291, 60), (285.47, 285.567, 60)]:
    setn(t, midi, start=to)

# 3:09-3:27 (m.66-73): the trumpets' line, both statements with their flourishes (not doubled; trombones and baritone
# double the horns), an octave down; m.74 is horns only
if on("tpt66"):
    remove_window(188.95, 207.6)
    line([(188.98, 0.82, 60), (189.84, 0.14, 61), (189.99, 0.14, 64), (190.13, 0.27, 65), (190.43, 0.27, 67), (190.74, 0.27, 65),
          (191.04, 0.27, 64), (191.35, 0.55, 64), (191.95, 0.55, 65), (192.54, 0.14, 67), (192.68, 0.14, 68), (192.82, 0.14, 67),
          (192.97, 0.14, 65), (193.12, 0.55, 67),
          (193.71, 0.07, 67), (193.78, 0.07, 68), (193.85, 0.14, 67), (194.00, 0.14, 65), (194.15, 0.14, 68), (194.29, 0.14, 67),
          (194.44, 0.14, 65), (194.59, 0.27, 64), (194.88, 0.07, 65), (194.96, 0.07, 67), (195.03, 0.14, 65), (195.18, 0.14, 64),
          (195.33, 0.14, 65), (195.48, 0.14, 64), (195.63, 0.14, 61), (195.78, 0.27, 60), (196.07, 0.27, 58), (196.37, 0.14, 60),
          (196.51, 0.14, 61), (196.66, 0.14, 64), (196.81, 0.14, 65), (196.96, 0.14, 64), (197.11, 0.14, 61), (197.25, 1.09, 60),
          (198.47, 0.82, 60), (199.33, 0.14, 61), (199.48, 0.14, 64), (199.63, 0.27, 65), (199.92, 0.27, 67), (200.21, 0.27, 65),
          (200.50, 0.27, 64), (200.79, 0.55, 64), (201.37, 0.55, 65), (201.94, 0.14, 67), (202.09, 0.14, 68), (202.23, 0.14, 67),
          (202.37, 0.14, 65), (202.51, 0.55, 67),
          (203.09, 0.07, 67), (203.16, 0.07, 68), (203.23, 0.14, 67), (203.37, 0.14, 65), (203.52, 0.14, 68), (203.67, 0.14, 67),
          (203.81, 0.14, 65), (203.95, 0.27, 64), (204.24, 0.07, 65), (204.31, 0.07, 67), (204.38, 0.14, 65), (204.52, 0.14, 64),
          (204.67, 0.14, 65), (204.81, 0.14, 64), (204.95, 0.14, 61), (205.10, 0.27, 60), (205.39, 0.27, 58), (205.68, 0.14, 60),
          (205.82, 0.14, 61), (205.97, 0.14, 64), (206.12, 0.14, 65), (206.26, 0.14, 64), (206.41, 0.14, 61), (206.55, 1.09, 60)])

    # (the flourishes' keys: the first half's G A-flat G F turns on J K J F ending E on D; the second half re-anchors up
    # and walks down F K, G L, ... C D, the B-flat on S at the run's end; m.69/73 climbs C D, D-flat F, E J, F K back down)
    k68 = ["J", "K", "J", "F", "K", "J", "F", "D", "K", "L", "K", "J", "K", "J", "F", "D", "S"]
    k69 = ["D", "F", "J", "K", "J", "F", "D"]
    for start, keys in [(193.71, k68), (196.37, k69), (203.09, k68), (205.68, k69)]:
        seq = sorted([r for r in rows if start - 0.005 <= r[0][0] < start + 3.0], key=lambda r: r[0][0])[:len(keys)]
        for r, key in zip(seq, keys):
            setn(r[0][0], r[0][2], pin=key)

# 3:42 (m.80-81): the band's figure as the main chart plays it (five notes, no extra eighth up front: user, Dec 17,
# "I hear the EXACT same pattern across the band here"), held / tapped the same way; m.81 as the trumpets play it
if on("m80"):
    remove(221.38, 67)
    setn(221.82, 69, start=221.379, end=221.92, hold=True)
    setn(222.32, 66, start=221.936, end=222.20, hold=False)
    setn(222.53, 67, start=222.261, end=222.79, hold=True)
    setn(223.00, 63, start=222.807, end=223.05, hold=False)
    setn(223.23, 66, start=223.12, end=223.67, hold=True)
    remove_window(223.6, 225.9)
    for t, end, midi, h in [(223.689, 223.89, 62, False), (223.91, 224.53, 63, True), (224.549, 224.80, 60, False),
                            (224.897, 225.35, 62, True), (225.373, 225.91, 58, True)]:
        add(t, end, midi, hold=h)

# 4:16 (m.95): the transcription's two notes that differ from the upper winds' unison line (official score: G, E-flat),
# and its extra G; the keys there come from the locked Upper Winds chart (section_sibling_keys)
remove(256.59, 79)
for r in rows:
    if abs(r[0][0] - 256.10) < 0.02 and r[0][2] == 75:
        r[0][2] = 79
    elif abs(r[0][0] - 256.43) < 0.02 and r[0][2] == 78:
        r[0][2] = 75

rows.sort(key=lambda r: (r[0][0], r[0][2]))
mo = [r[0] for r in rows]
sys.path.insert(0, "/Users/bmyersmorgan/Documents/GitHub/canterburyegg.github.io/concert-master/scripts")
from pathlib import Path
from timing.section_sibling_keys import sibling_pins
CM = Path("/Users/bmyersmorgan/Documents/GitHub/canterburyegg.github.io/concert-master")
print("sibling pins:", sibling_pins(mo, CM / "audio/arabesque.mp3", "upper-brass", CM / "audio-engine.js"))
d["melodyNotes"] = mo
d["beatLevels"] = [r[1] for r in rows]
d["layoutTimes"] = [r[2] for r in rows]
d["layoutEnds"] = [r[3] for r in rows]
open(dst, "w").write(json.dumps(d, separators=(",", ":")))
print(len(M), "->", len(rows))
