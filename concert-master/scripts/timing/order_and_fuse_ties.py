"""Enforce strict monotonic ordering and fuse un-articulated MIDI barline ties on identical pitch

(Moved verbatim from sync_score.process_pair: a post-warp timing rule; runs on the shared namespace.)
"""
import bisect
import json
import os

from timing import MISSING


def run(ns):
    _short_between_holds = ns.get('_short_between_holds', MISSING)
    a_ons_raw = ns.get('a_ons_raw', MISSING)
    ac_med = ns.get('ac_med', MISSING)
    ac_pk = ns.get('ac_pk', MISSING)
    dt = ns.get('dt', MISSING)
    fi = ns.get('fi', MISSING)
    fused_ties = ns.get('fused_ties', MISSING)
    is_long_tie = ns.get('is_long_tie', MISSING)
    k = ns.get('k', MISSING)
    mix_rms = ns.get('mix_rms', MISSING)
    np = ns.get('np', MISSING)
    r_min = ns.get('r_min', MISSING)
    r_pre = ns.get('r_pre', MISSING)
    warped = ns.get('warped', MISSING)
    wn = ns.get('wn', MISSING)

    # Enforce strict monotonic ordering and fuse un-articulated MIDI barline ties on identical pitch
    warped.sort(key=lambda x: x["start"])
    _sp = ns.get("score_path")
    _exact = _sp is not None and str(_sp).lower().endswith((".mxl", ".musicxml", ".xml"))
    _stv = [st for st in (ns.get("staves") or []) if not st.get("is_drum")]

    def _tutti_restrike(t):
        hit = [st["name"] for st in _stv if any(abs(float(m["start"]) - t) <= 0.02 for m in st["notes"])]
        return len(hit) >= 6 and any("timp" in h.lower() for h in hit)

    # (a section build re-strikes a note wherever the approved full chart strikes that note at that moment -- user,
    # Dec 11, Ride Upper Winds 3:13: the saxes' A on three downbeats in a row, the third fused into the second's hold,
    # "do the WWs not hit this chord the third time?")
    _full_strike = lambda wn: False  # noqa: E731
    _ap = ns.get("audio_path")
    if os.environ.get("CM_SECTION") and _ap is not None:
        _fp, _tp = _ap.with_suffix(".cadenza.json"), _ap.with_suffix(".timemap.json")
        if _fp.exists() and _tp.exists():
            _fm = json.loads(_fp.read_text(encoding="utf-8")).get("melodyNotes", [])
            _tm = json.loads(_tp.read_text(encoding="utf-8"))
            _xs, _ys = [], []
            for _p in _tm:
                if (not _xs or _p[0] > _xs[-1] + 1e-4) and (not _ys or _p[1] >= _ys[-1]):
                    _xs.append(_p[0])
                    _ys.append(_p[1])

            def _clock(sc):
                i = max(1, min(len(_xs) - 1, bisect.bisect_left(_xs, sc)))
                return _ys[i - 1] + (_ys[i] - _ys[i - 1]) * (sc - _xs[i - 1]) / ((_xs[i] - _xs[i - 1]) or 1)

            def _full_strike(wn):
                if len(_xs) < 2 or wn.get("score_start") is None:
                    return False
                t = _clock(float(wn["score_start"]))
                return any(abs(float(f[0]) - t) < 0.08 and int(f[2]) == int(wn["midi"]) for f in _fm)

    # (a repeat of a long held note that starts a moving figure is struck: the part goes straight on to another note --
    # user, Dec 11, Ride Upper Brass 0:59 / 1:04 / 1:08, the horns' two-bar E-flat then E-flat F-sharp E-flat F; "LGTM")
    def _starts_figure(i, wn, held):
        nx = warped[i + 1] if i + 1 < len(warped) else None
        return (os.environ.get("CM_SECTION") is not None and nx is not None and held["score_dur"] >= 1.5
                and wn["score_dur"] <= 0.75 and int(nx["midi"]) != int(wn["midi"])
                and float(nx["start"]) - float(wn["start"]) <= float(wn["end"]) - float(wn["start"]) + 0.08)

    # (a section build ties a note over the bar line to the same note in the same part, written straight on: the PDF
    # can't show the tie -- user, Dec 14, Ride Low Winds 2:53, the bass clarinet's E-flat into m.149 struck twice on D:
    # "my problem is the back-to-back Ds")
    try:
        import meter_grid as _mg
        _downs = [float(g[0]) for g in _mg.grid()]
    except Exception:
        _downs = []

    def _bar_tie(wn, held):
        return (os.environ.get("CM_SECTION") == "low-winds" and _downs and wn["staff"] == held["staff"]
                and wn["midi"] == held["midi"] and wn["score_gap_prev"] <= 0.02 and held["score_dur"] >= 0.3
                and wn["score_dur"] > held["score_dur"] + 0.01
                and any(abs(float(wn.get("score_start", -9)) - g) < 0.02 for g in _downs))

    fused_ties = []
    for _i, wn in enumerate(warped):
        if fused_ties and _bar_tie(wn, fused_ties[-1]) and not _full_strike(wn) and not _starts_figure(_i, wn, fused_ties[-1]):
            fused_ties[-1]["end"] = max(fused_ties[-1]["end"], wn["end"])
            fused_ties[-1]["dur"] = fused_ties[-1]["end"] - fused_ties[-1]["start"]
            fused_ties[-1]["score_dur"] += wn["score_dur"]
            continue
        if fused_ties and wn["start"] - fused_ties[-1]["start"] < 0.048:
            if wn["score_dur"] > fused_ties[-1]["score_dur"] * 1.5 and wn["end"] > fused_ties[-1]["end"] + 0.20:
                if fused_ties[-1]["score_dur"] >= 0.25 and wn["end"] > fused_ties[-1]["start"] + 0.35:
                    wn["start"] = fused_ties[-1]["start"] + 0.08
                    wn["dur"] = wn["end"] - wn["start"]
                    fused_ties[-1]["end"] = wn["start"] - 0.015
                    fused_ties[-1]["dur"] = fused_ties[-1]["end"] - fused_ties[-1]["start"]
                else:
                    fused_ties[-1] = wn
                    continue
            else:
                continue
        if (
            fused_ties
            and not wn.get("is_coda_fanfare_tap")
            and not wn.get("keep_restrike")  # (reentry_starts_phrase)
            # (an exact score's separate, written-apart strike in the same part is a re-strike, not a tie: Jupiter
            # 7:33's trumpets 75 | 75 | 75 a beat each. The audio check below ran at the warp's time, before the
            # song's time map moves the line onto the recording's attacks.)
            and not (_exact and wn["staff"] == fused_ties[-1]["staff"] and wn["score_gap_prev"] >= 0.08)
            and not (wn is warped[-1] and wn["score_gap_prev"] >= 0.08)
            # (nor is the whole band striking the chord again, 6+ parts and the timpani together: Mars 7:40-7:46's
            # hammered chords 79 | 79 79 79 with no gap written between them; user, Nov 20: "I'm missing the third hit of
            # this chord")
            and not (_exact and _tutti_restrike(float(wn["score_start"])))
            and wn["midi"] == fused_ties[-1]["midi"]
            and not _full_strike(wn)
            and not _starts_figure(_i, wn, fused_ties[-1])
            and fused_ties[-1]["score_dur"] >= 0.68
            and wn["score_dur"] >= 0.35
            and ((wn["start"] - fused_ties[-1]["end"]) <= 0.085 or (wn["score_gap_prev"] <= 0.03 and wn["staff"] == fused_ties[-1]["staff"]))
        ):
            # Check if the live performance actually re-articulated this repeated pitch!
            fi = int(round(wn["start"] / dt))
            if 3 < fi < len(mix_rms) - 4:
                ac_pk = float(np.max(a_ons_raw[fi - 2 : fi + 3]))
                ac_med = float(np.median(a_ons_raw[max(0, fi - 25) : min(len(a_ons_raw), fi + 25)])) + 1e-6
                r_pre = float(np.max(mix_rms[max(0, fi - 10) : max(1, fi - 1)])) + 1e-6
                r_min = float(np.min(mix_rms[fi - 3 : fi + 2]))
                is_long_tie = wn["score_gap_prev"] <= 0.03 and wn["staff"] == fused_ties[-1]["staff"] and fused_ties[-1]["score_dur"] >= 1.0
                if ((ac_pk / ac_med) < 1.55 and (r_min / r_pre) > 0.62) or (is_long_tie and (r_min / r_pre) > 0.78 and (ac_pk / ac_med) < 2.1):
                    # Pure tied sustain across MIDI/PDF barline or internal tie -> fuse into unbroken Hold Ribbon!
                    fused_ties[-1]["end"] = max(fused_ties[-1]["end"], wn["end"])
                    fused_ties[-1]["dur"] = fused_ties[-1]["end"] - fused_ties[-1]["start"]
                    fused_ties[-1]["score_dur"] += wn["score_dur"]
                    continue
        fused_ties.append(wn)
    warped = fused_ties

    def _short_between_holds(k):
        # A short note sitting between two notes of its own part that are each at least twice as long (e.g. Guthix
        # 1:05's half-beat Choir Bb between a 4-beat and a 2-beat hold) is part of a sustained line, not a walking step.
        me = warped[k]
        prv = next((warped[j] for j in range(k - 1, -1, -1) if warped[j].get("staff") == me.get("staff")), None)
        nxt = next((warped[j] for j in range(k + 1, len(warped)) if warped[j].get("staff") == me.get("staff")), None)
        return (
            prv is not None and nxt is not None
            and float(nxt["start"]) - float(me["start"]) < 0.78
            and prv["score_dur"] >= 2 * me["score_dur"]
            and nxt["score_dur"] >= 2 * me["score_dur"]
        )

    for k in range(len(warped) - 1):
        if warped[k]["end"] > warped[k + 1]["start"] - 0.015:
            warped[k]["end"] = max(warped[k]["start"] + 0.035, warped[k + 1]["start"] - 0.015)
            warped[k]["dur"] = warped[k]["end"] - warped[k]["start"]
        if warped[k].get("is_ostinato_landing"):
            warped[k]["end"] = max(
                warped[k]["end"],
                min(warped[k + 1]["start"] - 0.015, warped[k]["start"] + max(0.68, warped[k]["score_dur"])),
            )
            warped[k]["dur"] = warped[k]["end"] - warped[k]["start"]
        # Prevent walking quarter-note / triplet steps (score_dur 0.45..0.64s, audio dur < 0.72s) from randomly
        # crossing the 0.46s Hold Ribbon threshold when moving directly into the next note. Longer written notes
        # (dotted quarters and up, e.g. Sevens 2:32 trumpet 82 -> 84) are sustained, so they stay holds.
        elif (
            0.45 <= warped[k]["score_dur"] <= 0.64
            and not warped[k].get("keep_hold")
            and not _short_between_holds(k)
            and warped[k]["dur"] < 0.72
            and (warped[k + 1]["start"] - warped[k]["start"]) < 0.78
        ):
            warped[k]["end"] = min(warped[k]["end"], warped[k]["start"] + 0.32)
            warped[k]["dur"] = warped[k]["end"] - warped[k]["start"]

    if _short_between_holds is not MISSING:
        ns['_short_between_holds'] = _short_between_holds
    if ac_med is not MISSING:
        ns['ac_med'] = ac_med
    if ac_pk is not MISSING:
        ns['ac_pk'] = ac_pk
    if fi is not MISSING:
        ns['fi'] = fi
    if fused_ties is not MISSING:
        ns['fused_ties'] = fused_ties
    if is_long_tie is not MISSING:
        ns['is_long_tie'] = is_long_tie
    if k is not MISSING:
        ns['k'] = k
    if r_min is not MISSING:
        ns['r_min'] = r_min
    if r_pre is not MISSING:
        ns['r_pre'] = r_pre
    if warped is not MISSING:
        ns['warped'] = warped
    if wn is not MISSING:
        ns['wn'] = wn
