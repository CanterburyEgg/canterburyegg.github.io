"""Held runs alike (section builds): in a run of three or more notes of the same written length, where most of them
hold, every one holds -- user, Dec 11, Ride Upper Brass 1:18: the horns' F at m.65, the same length as the held E-flat
F-sharp E-flat around it, shortened to a tap; "LGTM". Runs after section_full_timing, which copies the full chart's
lengths.
"""
import os


def run(ns):
    if not os.environ.get("CM_SECTION"):
        return
    mo, warped = ns.get("melody_out"), ns.get("warped")
    if not isinstance(mo, list) or not isinstance(warped, list) or len(mo) != len(warped):
        return
    # (a by-ear 'taps' correction stays a tap in the section whose instrument it names -- Ride 1:18.5, the alto sax
    # clips the walk-down's last note to breathe; user, Dec 11: "I believe in the main chart this note is intentionally
    # clipped as a correction")
    import json
    import re
    from pathlib import Path
    import sections as _sections
    keep_taps = []
    sp = ns.get("score_path")
    if sp is not None:
        cf = Path(__file__).resolve().parents[1] / f"{sp.stem.split('.')[0].lower()}_corrections.json"
        if cf.exists():
            for tp in json.loads(cf.read_text(encoding="utf-8")).get("taps", []):
                m_ = re.search(r"(piccolo|flute|oboe|soprano sax|alto sax|tenor sax|baritone sax|bass clarinet|clarinet|"
                               r"bassoon|trumpet|horn|trombone|euphonium|tuba)", str(tp.get("why", "")).lower())
                if not m_ or _sections.section_of(m_.group(1).title()) == os.environ.get("CM_SECTION"):
                    keep_taps.append((float(tp.get("time", -9)), int(tp.get("midi", -1))))
    held = lambda r: len(r) > 8 and r[8] in (1, 2) or float(r[1]) - float(r[0]) >= 0.5  # noqa: E731
    n = len(mo)
    fixed = 0
    i = 0
    while i < n:
        sd = float(warped[i].get("score_dur", 0) or 0)
        j = i
        while j + 1 < n and abs(float(warped[j + 1].get("score_dur", 0) or 0) - sd) < 0.03 and \
                float(mo[j + 1][0]) - float(mo[j][0]) < 1.2:
            j += 1
        run_ = list(range(i, j + 1))
        if sd >= 0.4 and len(run_) >= 3 and sum(1 for k in run_ if held(mo[k])) >= 0.5 * len(run_):
            for k in run_:
                if held(mo[k]) or any(abs(float(mo[k][0]) - t) < 0.08 and int(mo[k][2]) == m for t, m in keep_taps):
                    continue
                nxt = float(mo[k + 1][0]) if k + 1 < n else float(mo[k][0]) + sd
                while len(mo[k]) < 9:
                    mo[k].append(0)
                mo[k][1] = round(max(float(mo[k][1]), nxt - 0.02), 4)
                mo[k][8] = 1
                fixed += 1
        i = j + 1
    if fixed:
        print(f"    -> held runs alike: {fixed} note(s) held with the rest of their run")
