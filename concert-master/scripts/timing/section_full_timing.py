"""Section charts keep the full chart's timing (user, Dec 8: "you're matching the timings to the official chart,
right?"). A section build lines up with the recording the same way, but its timing rules see different neighbours, so
the same written moment could land 20-80 ms apart from the approved full chart. Here, in a section build only:
  - a note the full chart also plays (same pitch class, within 80 ms) moves to the full chart's time;
  - any other note that starts within 50 ms of a full-chart note moves onto it (the same beat, in another part).
The full chart is the stored, approved one: audio/<recording stem>.cadenza.json.
"""
import bisect
import json
import os


def run(ns):
    if not os.environ.get("CM_SECTION"):
        return
    mo, audio_path = ns.get("melody_out"), ns.get("audio_path")
    if not isinstance(mo, list) or audio_path is None:
        return
    full_path = audio_path.with_suffix(".cadenza.json")
    if not full_path.exists():
        return
    full = json.loads(full_path.read_text(encoding="utf-8")).get("melodyNotes", [])
    ft = [float(r[0]) for r in full]
    same = beat = 0
    for k, r in enumerate(mo):
        t = float(r[0])
        i = bisect.bisect_left(ft, t - 0.08)
        near = [f for f in full[i:i + 8] if abs(float(f[0]) - t) < 0.08]
        if not near:
            continue
        match = [f for f in near if int(f[2]) % 12 == int(r[2]) % 12]
        if match:
            to = float(min(match, key=lambda f: abs(float(f[0]) - t))[0])
            same += 1
        else:
            f = min(near, key=lambda f: abs(float(f[0]) - t))
            if abs(float(f[0]) - t) >= 0.05:
                continue
            to = float(f[0])
            beat += 1
        d = to - t
        if abs(d) < 0.0005:
            continue
        # (never past a neighbour: the notes stay in order, index-aligned with the build's other lists)
        if (k > 0 and to <= float(mo[k - 1][0])) or (k + 1 < len(mo) and to >= float(mo[k + 1][0])):
            continue
        r[0] = round(to, 4)
        r[1] = round(max(to + 0.04, float(r[1]) + d), 4)
    print(f"    -> section timing from the full chart: {same} shared notes, {beat} on its beats")
