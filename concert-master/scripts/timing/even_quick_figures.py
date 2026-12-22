"""Quick figures play straight in a section chart: a run of three or more quick notes (up to ~0.3s apart, 2s at most)
plays its written rhythm in the recording too, between its first note and the
note it lands on, instead of following every small wobble the alignment finds. User, Dec 16, Arabesque Upper Winds: "a
lot of the sixteenth- and thirty-second-note flourishes aren't evenly spaced with themselves. I think it's trying to
match to the audio, but I'd rather just play the figure straight."; "I'm even looking at two- or three-note
patterns" -- so three notes count: two quick notes and the one they land on.

Left alone: notes moved by ear (audio_moves), restored notes (an approved chart's timing, e.g. Arabesque 1:00's
accelerating figure), grace notes, and the Percussion chart (its drums have their own steady-pulse rule).
"""
import os


def run(ns):
    # (full charts too when asked -- CM_EVEN_FIGURES=1 -- so a stored, approved full chart only changes on purpose)
    if os.environ.get("CM_SECTION") == "percussion" or (not os.environ.get("CM_SECTION") and not os.environ.get("CM_EVEN_FIGURES")):
        return
    mo, warped = ns.get("melody_out"), ns.get("warped")
    if not isinstance(mo, list) or not isinstance(warped, list) or len(mo) != len(warped) or len(mo) < 4:
        return

    def ok(k):
        w = warped[k]
        return (w.get("score_start") is not None and not w.get("audio_moved") and not w.get("is_grace") and not w.get("full_snapped")
                and not str(w.get("staff", "")).startswith("Restored"))

    evened = groups = 0
    # (CM_FIGURES_LOG=<path>: write every move, for patching an approved chart with just one kind of move)
    log = [] if os.environ.get("CM_FIGURES_LOG") else None
    i = 0
    n = len(mo)
    while i < n - 2:
        if not ok(i):
            i += 1
            continue
        step = float(warped[i + 1]["score_start"]) - float(warped[i]["score_start"]) if ok(i + 1) else 0
        j = i + 1
        # (any quick written rhythm, not only even steps: an eighth and two sixteenths play as written -- user, Dec 17,
        # Arabesque Upper Winds 2:29, "the second pattern here of F FJF might be mis-spaced"; kept to a quick stretch,
        # 2s at most, so the tempo can't drift inside it)
        if step > 0.01 and float(mo[i + 1][0]) - float(mo[i][0]) <= 0.3:
            while j + 1 < n and ok(j + 1):
                s_ = float(warped[j + 1]["score_start"]) - float(warped[j]["score_start"])
                gap_ = float(mo[j + 1][0]) - float(mo[j][0])
                if s_ <= 0.01 or gap_ > 0.3 or float(mo[j + 1][0]) - float(mo[i][0]) > 2.0 or s_ > 2.5 * step or step > 2.5 * s_:
                    break
                j += 1
        # (i..j: an evenly written quick figure -- its first and last notes stay where they are)
        # (repeated notes play their written rhythm too -- user, Dec 17, Arabesque Upper Brass 2:19.8, "this trio of Ds
        # has the last two too close together"; a chord struck with them follows, since the ensemble hits are timed
        # from these notes later in the build) -- unless they're already evenly spaced: then the recording's steady
        # pulse stands (Arabesque 2:14, the F and C pulses sit right on the band's attacks)
        if j - i >= 2 and len({int(mo[k][2]) for k in range(i, j + 1)}) == 1:
            gaps_ = [float(mo[k + 1][0]) - float(mo[k][0]) for k in range(i, j)]
            if max(gaps_) <= 1.25 * min(gaps_):
                i = j
                continue
        if j - i >= 2:
            t0, t1 = float(mo[i][0]), float(mo[j][0])
            s0, s1 = float(warped[i]["score_start"]), float(warped[j]["score_start"])
            for k in range(i + 1, j):
                to = t0 + (t1 - t0) * (float(warped[k]["score_start"]) - s0) / (s1 - s0)
                d = to - float(mo[k][0])
                if abs(d) > 0.002:
                    dur = float(mo[k][1]) - float(mo[k][0])
                    # (timing only: the keys stay laid out on the note's time from before -- layoutTimes, write_payload)
                    w = warped[k]
                    if "pre_rhythm_t" not in w or "rhythm_to" not in w or abs(float(w["rhythm_to"]) - float(mo[k][0])) > 1e-3:
                        w["pre_rhythm_t"] = float(mo[k][0])
                        w["pre_rhythm_e"] = float(mo[k][1])
                    w["rhythm_to"] = round(to, 4)
                    w["rhythm_end"] = round(to + dur, 4)
                    mo[k][0] = round(to, 4)
                    mo[k][1] = round(to + dur, 4)
                    evened += 1
                    if log is not None:
                        log.append({"from": float(w["pre_rhythm_t"]), "to": round(to, 4), "midi": int(mo[k][2]),
                                    "repeat": len({int(mo[q][2]) for q in range(i, j + 1)}) == 1})
            groups += 1
            i = j
        else:
            i += 1
    if log is not None:
        import json
        with open(os.environ["CM_FIGURES_LOG"], "w") as f:
            json.dump(log, f)
    if evened:
        print(f"    -> quick figures played straight: {evened} notes in {groups} figures")
