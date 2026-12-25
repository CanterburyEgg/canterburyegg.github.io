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
from pathlib import Path


def _is_drum(r):
    # (a Percussion chart's drum note: its pitch is only a stand-in for its key -- 60 / 63 / 66 / 69 with a key hint)
    return os.environ.get("CM_SECTION") == "percussion" and len(r) > 6 and 20 <= int(r[6] or 0) < 30 and \
        int(r[2]) in (60, 63, 66, 69)


ns_audio_stem = []


def _place(mo, warped, tm_pairs, full, windows=(), real_windows=()):
    """Puts the section's notes on the full chart's clock (tm_pairs: (score, audio)) and its note times (full)."""
    if tm_pairs and isinstance(warped, list) and len(warped) == len(mo):
        xs, ys = [], []
        for s_, a_ in tm_pairs:
            if xs and s_ <= xs[-1] + 1e-4:
                continue
            if ys and a_ < ys[-1]:
                continue
            xs.append(s_)
            ys.append(a_)

        def clock(sc):
            i = bisect.bisect_left(xs, sc)
            if i <= 0:
                return ys[0] + (sc - xs[0])
            if i >= len(xs):
                return ys[-1] + (sc - xs[-1])
            x0, x1, y0, y1 = xs[i - 1], xs[i], ys[i - 1], ys[i]
            return y0 + (y1 - y0) * (sc - x0) / (x1 - x0)

        moved = 0
        for r, w in zip(mo, warped):
            if w.get("score_start") is None or w.get("audio_moved"):
                continue
            to = clock(float(w["score_start"]))
            d = to - float(r[0])
            if abs(d) > 0.0005:
                r[0] = round(to, 4)
                r[1] = round(max(to + 0.04, float(r[1]) + d), 4)
                moved += 1
            # (a band transcription's string line, sustained in the winds (sections.strings_to_band): a long note's end on
            # the same clock as its start -- the section's own alignment can squeeze a long hold
            # where nothing else moves -- Mercury Upper Winds 0:34.5, the high E held to 0:41.5 came out 4.9 s instead
            # of 7; user, Dec 21: "THIS is where the piccolo hold should end")
            if not os.environ.get("CM_NO_LONG_HOLD") and (str(w.get("staff", "")).endswith(" (held)") or (str(w.get("staff", "")).split(" from ")[0] in ("Clarinet", "Bass Clarinet") and " from " in str(w.get("staff", "")))) and w.get("score_dur") and (float(w["score_dur"]) >= 2.0 or str(w.get("staff", "")).endswith(" (held)")):
                e = clock(float(w["score_start"]) + float(w["score_dur"]))
                if os.environ.get("CM_HOLD_DEBUG"):
                    print("HOLDDBG", w.get("staff"), w["score_start"], w["score_dur"], r[:2], e)
                if e > float(r[1]) + 0.3:
                    r[1] = round(e, 4)
                    if not str(w.get("staff", "")).endswith(" (held)"):
                        w["_ext"] = True  # (a plan's hold is held to the plan's end, whatever the build passes under it)
        order = sorted(range(len(mo)), key=lambda k: float(mo[k][0]))
        mo[:] = [mo[k] for k in order]
        warped[:] = [warped[k] for k in order]
        for k in range(len(mo)):
            if warped[k].pop("_ext", None) and k + 1 < len(mo):
                mo[k][1] = round(max(float(mo[k][0]) + 0.04, min(float(mo[k][1]), float(mo[k + 1][0]) - 0.1)), 4)
    else:
        moved = None
    ft = [float(r[0]) for r in full]
    # (inside the song's restore windows the full chart's notes were restored from an earlier approved chart, off the
    # score clock, so a section's notes can land up to 0.6s from them: each phrase of the section (notes under 0.6s
    # apart) moves by its notes' common offset to the full chart's same notes, where most of them have one and agree.
    # Mercury Upper Winds 2:17; user, Dec 22: "these notes are horridly mis-timed")
    # (octave matches can be turned off per section -- "no_octave_snap" in its corrections file -- for a chart approved
    # before they existed)
    _octave_ok = not os.environ.get("CM_NO_OCTAVE_SNAP")
    try:
        _cfo = Path(__file__).resolve().parents[1] / f"{ns_audio_stem[0]}.{os.environ.get('CM_SECTION')}_corrections.json"
        if ns_audio_stem and _cfo.exists() and json.loads(_cfo.read_text(encoding="utf-8")).get("no_octave_snap"):
            _octave_ok = False
    except Exception:  # noqa: BLE001
        pass
    if windows and not os.environ.get("CM_NO_WINDOW_SNAP"):
        inw = [k for k, r in enumerate(mo) if windows == "all" or any(a0 <= float(r[0]) < a1 for a0, a1 in windows)]
        phrases, cur = [], []
        for k in inw:
            if cur and (k != cur[-1] + 1 or float(mo[k][0]) - float(mo[cur[-1]][0]) >= 0.6):
                phrases.append(cur)
                cur = []
            cur.append(k)
        if cur:
            phrases.append(cur)
        for ph in phrases:
            if len(ph) < 3:
                continue
            seq = [int(mo[k][2]) for k in ph]
            # (the full chart playing a stretch of the phrase's very notes in order (the whole phrase, or failing that
            # its stretches of 4+ notes), starting nearest: each of those notes takes the full note's time.
            # Mercury Upper Winds 2:40, a run whose phrase carries one extra note the full chart doesn't)
            p = 0
            while p < len(ph):
                t0 = float(mo[ph[p]][0])
                # (0.8s of reach only inside a restore window; elsewhere 0.25s, so a repeated figure never snaps onto
                # its neighbouring statement -- Mercury Upper Winds 0:26, the A C-sharp E figure)
                reach = 0.8 if windows != "all" or any(a0 <= t0 < a1 for a0, a1 in real_windows) else 0.25
                i = bisect.bisect_left(ft, t0 - reach)
                best = None
                while i < len(full) and float(full[i][0]) <= t0 + reach:
                    # (the same notes, or the same notes an octave or two apart -- the band's bassoons play the cor
                    # anglais' lick an octave down: Mercury Low Winds 2:14, user, Dec 24: "is this not the bassoon lick")
                    off = int(full[i][2]) - seq[p]
                    n = 0
                    # (octave matches only inside a restore window, where the section's clock can be far off the
                    # full chart's: elsewhere a scale run an octave away matches one note over and every note slides
                    # onto its neighbour's time -- Mercury Low Winds 2:52, the cellos' D E F-sharp doubled a note)
                    _in_rw = any(a0 <= t0 < a1 for a0, a1 in real_windows)
                    if (off == 0 or (_octave_ok and _in_rw and off % 12 == 0 and abs(off) <= 24)):
                        while p + n < len(seq) and i + n < len(full) and int(full[i + n][2]) - seq[p + n] == off:
                            n += 1
                    d0 = abs(float(full[i][0]) - t0)
                    if n >= min(4, len(ph)) and (best is None or (-d0, n) > (-best[1], best[0])):
                        best = (n, d0, i)
                    i += 1
                if best is None or best[0] < min(4, len(ph)):
                    p += 1
                    continue
                for q in range(best[0]):
                    k = ph[p + q]
                    to = float(full[best[2] + q][0])
                    d = to - float(mo[k][0])
                    mo[k][0] = round(to, 4)
                    mo[k][1] = round(max(to + 0.04, float(mo[k][1]) + d), 4)
                    if isinstance(warped, list) and len(warped) == len(mo):
                        warped[k]["full_snapped"] = True  # (even_quick_figures leaves these on the full chart's times)
                p += best[0]
        order = sorted(range(len(mo)), key=lambda k: float(mo[k][0]))
        if isinstance(warped, list) and len(warped) == len(mo):
            warped[:] = [warped[k] for k in order]
        mo[:] = [mo[k] for k in order]
    same = beat = 0
    for k, r in enumerate(mo):
        t = float(r[0])
        if isinstance(warped, list) and len(warped) == len(mo) and warped[k].get("audio_moved"):
            continue
        i = bisect.bisect_left(ft, t - 0.08)
        near = [f for f in full[i:i + 8] if abs(float(f[0]) - t) < 0.08]
        if not near:
            continue
        match = [f for f in near if int(f[2]) % 12 == int(r[2]) % 12]
        # (a drum note's pitch is only a stand-in for its key, so it never matches a band note by pitch -- that gave
        # crashes holds by accident; user, Dec 15: "if so we should fix that". Instead a drum hit on the band's long held
        # note rings with it, whatever key it's on -- Ride Percussion 3:15, the hit lost its hold when the crash moved
        # to K)
        if _is_drum(r):
            match = [f for f in near if abs(float(f[0]) - t) < 0.05 and float(f[1]) - float(f[0]) >= 1.0]
        if match:
            f = min(match, key=lambda f: abs(float(f[0]) - t))
            to = float(f[0])
            same += 1
            # (a note the full chart also plays takes its length too, so a tap stays a tap -- user, Dec 9: the last
            # note "shouldn't be a hold. It's not in the main chart")
            if not (k > 0 and to <= float(mo[k - 1][0])) and not (k + 1 < len(mo) and to >= float(mo[k + 1][0])):
                # (unless the full chart only cuts it short because its own line moves on to another note: then the
                # section keeps its length -- Sevens Upper Winds 1:53, the clarinets' two-bar F, cut to half a second
                # where the full chart turns to the low brass; user, Dec 9: "to my ear lasts a LOT longer")
                fi = full.index(f)
                nxt = full[fi + 1] if fi + 1 < len(full) else None
                own_end = float(r[1]) + (to - t)
                cut = nxt is not None and float(nxt[0]) - float(f[1]) < 0.1 and float(nxt[0]) < own_end - 0.1
                r[0] = round(to, 4)
                if cut:
                    r[1] = round(own_end, 4)
                    continue
                # (and where both are long holds and the section's runs on after the full chart lets go, with nothing in
                # the full chart in between, the section keeps holding up to the full chart's next note -- Mercury
                # Upper Winds 0:34.5, the high E: the band's piccolo holds to 0:41.5 where the full chart's piccolo stops at
                # 0:39.4; user, Dec 21: "THIS is where the piccolo hold should end")
                _st = str(warped[k].get("staff", "")) if isinstance(warped, list) and len(warped) == len(mo) else ""
                _ph = isinstance(warped, list) and len(warped) == len(mo) and str(warped[k].get("staff", "")).endswith(" (held)")
                if not os.environ.get("CM_NO_LONG_HOLD") and own_end > float(f[1]) + 0.2 and (_ph or (
                        " from " in _st and _st.split(" from ")[0] in ("Clarinet", "Bass Clarinet") and float(f[1]) - float(f[0]) >= 1.0)):
                    lim = float(nxt[0]) - 0.1 if nxt is not None else own_end
                    if k + 1 < len(mo) and not _ph:
                        lim = min(lim, float(mo[k + 1][0]) - 0.1)
                    if _ph:
                        lim = own_end
                    r[1] = round(max(float(f[1]), min(own_end, lim)), 4)
                    continue
                r[1] = round(float(f[1]), 4)
                if len(r) > 8 and len(f) <= 8:
                    r[8] = 0
                elif len(r) > 8 and len(f) > 8:
                    r[8] = f[8]
            continue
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
    return moved, same, beat


def run(ns):
    if not os.environ.get("CM_SECTION"):
        return
    mo, audio_path = ns.get("melody_out"), ns.get("audio_path")
    if not isinstance(mo, list) or audio_path is None:
        return
    full_path = audio_path.with_suffix(".cadenza.json")
    if not full_path.exists():
        return
    warped = ns.get("warped")
    tm_path = audio_path.with_suffix(".timemap.json")
    tm = json.loads(tm_path.read_text(encoding="utf-8")) if tm_path.exists() else []
    payload = json.loads(full_path.read_text(encoding="utf-8"))
    # (the full chart's grace notes aren't beats: no section note moves onto one -- full_graces.py)
    _gr = {round(float(t), 3) for t in payload.get("graceTimes", [])}
    _keep = [i for i, r in enumerate(payload.get("melodyNotes", [])) if round(float(r[0]), 3) not in _gr]
    full = [payload["melodyNotes"][i] for i in _keep]
    # (the same placement on the full chart's layout clock -- its times from before evening out repeated statements --
    # gives each section note the time its keys are laid out at, so the full chart's timing clean-up never re-keys a
    # section either; user, Dec 9, Upper Winds locked: "consider this locked")
    lt, le = payload.get("layoutTimes"), payload.get("layoutEnds")
    if lt and le and len(lt) == len(le) == len(payload.get("melodyNotes", [])):
        lt, le = [lt[i] for i in _keep], [le[i] for i in _keep]
    lay = None
    if isinstance(warped, list) and len(warped) == len(mo) and lt and le and len(lt) == len(full) == len(le):
        import copy
        for k, w in enumerate(warped):
            w["_sft"] = k
        mo_l, w_l = copy.deepcopy(mo), copy.deepcopy(warped)
        full_l = [[lt[i], le[i]] + list(r[2:]) for i, r in enumerate(full)]
        _place(mo_l, w_l, [(p[0], p[2] if len(p) > 2 else p[1]) for p in tm], full_l)
        lay = {w["_sft"]: (float(r[0]), float(r[1])) for r, w in zip(mo_l, w_l)}
    _wins = []
    _srp = Path(__file__).resolve().parents[1] / f"{audio_path.stem.lower()}_restore.json"
    if _srp.exists():
        _wins = [tuple(w) for w in json.loads(_srp.read_text(encoding="utf-8")).get("windows", [])]
    # (a band transcription's sections: everywhere, a phrase playing the full chart's very notes takes their times -- the
    # section's own clock drifts 0.1s off them in places; Mercury Upper Winds 2:42, the E-flat G B-flat D figure)
    _real_wins = list(_wins)
    try:
        import sections as _sec
        if audio_path.stem.lower() in _sec.BAND_STRINGS:
            _wins = "all"
    except Exception:  # noqa: BLE001
        pass
    # (a section approved before this snap existed keeps the times it was approved with: its corrections file says
    # "no_full_snap" -- Mercury Upper Brass, locked Dec 21, would shift up to 0.1s)
    try:
        _cfs = Path(__file__).resolve().parents[1] / f"{audio_path.stem.lower()}.{os.environ.get('CM_SECTION')}_corrections.json"
        if _cfs.exists() and json.loads(_cfs.read_text(encoding="utf-8")).get("no_full_snap"):
            _wins, _real_wins = [], []
    except Exception:  # noqa: BLE001
        pass
    ns_audio_stem[:] = [audio_path.stem.lower()]
    moved, same, beat = _place(mo, warped, [(p[0], p[1]) for p in tm], full, _wins, _real_wins)
    if moved is not None:
        print(f"    -> section notes on the full chart's clock: {moved} moved")
    if lay is not None:
        for r, w in zip(mo, warped):
            k = w.pop("_sft", None)
            if k is None or k not in lay:
                continue
            lt0, le0 = lay[k]
            if abs(lt0 - float(r[0])) > 1e-4:
                w["pre_rhythm_t"], w["rhythm_to"] = lt0, float(r[0])
            if abs(le0 - float(r[1])) > 1e-4:
                w["pre_rhythm_e"], w["rhythm_end"] = le0, float(r[1])
    print(f"    -> section timing from the full chart: {same} shared notes, {beat} on its beats")
    # (a section note the full chart also plays -- same moment, same pitch class -- trills only if the full chart's does:
    # the full chart's trills are the ones confirmed by ear; a "tr" the score reader finds isn't enough. User, Dec 16,
    # Arabesque Upper Winds 0:36: "is that true in the main chart?" -- a K hold there, untrilled, came out J J J)
    if os.environ.get("CM_SECTION") != "percussion":
        ft_ = [float(f[0]) for f in full]
        for r in mo:
            i_ = bisect.bisect_left(ft_, float(r[0]) - 0.05)
            f = next((f for f in full[i_:i_ + 6] if abs(float(f[0]) - float(r[0])) < 0.05 and int(f[2]) % 12 == int(r[2]) % 12), None)
            if f is None:
                continue
            want = int(f[9]) if len(f) > 9 else 0
            have = int(r[9]) if len(r) > 9 else 0
            # (it only ever takes a trill away: a section that lacks one keeps its plain hold -- Ride Low Winds 1:05.8)
            if have and not want:
                while len(r) < 10:
                    r.append(0)
                r[9] = want
    # (a section's last held note rings until the song's last hit in the full chart -- user, Dec 11, Ride Upper Winds
    # 3:19: "the chord should hold all the way to the last hit in the chart")
    if mo and full and float(mo[-1][1]) - float(mo[-1][0]) >= 0.5:
        last_hit = max(float(f[0]) for f in full)
        if float(mo[-1][1]) < last_hit:
            print(f"    -> last held note rings to the last hit: {float(mo[-1][1]):.2f} -> {last_hit:.2f}")
            mo[-1][1] = round(last_hit, 4)
            if isinstance(warped, list) and len(warped) == len(mo) and "rhythm_end" in warped[-1]:
                warped[-1]["rhythm_end"] = mo[-1][1]
    # (a section chart's key pins, <song>.<section>_restore.json 'pins' [audio time, lane], are matched on these final
    # times: restore_pins runs before the notes move onto the full chart's clock, so its times don't line up yet)
    sp = ns.get("score_path")
    # (a section's 'taps' corrections, [{time, midi}] (as ringing_quarters_hold reads them), by ear: a note that takes a hold from the full chart but is a hit
    # in this section -- Arabesque Upper Winds 4:34, the rip's top G; user, Dec 16: "to my ear it should be a hit")
    cf_ = Path(__file__).resolve().parents[1] / f"{sp.stem.lower()}_corrections.json" if sp is not None else None
    if cf_ is not None and cf_.exists():
        for tp in json.loads(cf_.read_text(encoding="utf-8")).get("taps", []):
            for r in mo:
                if abs(float(r[0]) - float(tp.get("time", tp.get("audio", -9)))) < 0.05 and int(r[2]) == int(tp["midi"]):
                    r[1] = round(min(float(r[1]), float(r[0]) + 0.12), 4)
                    if len(r) > 8:
                        r[8] = 0
    rp = Path(__file__).resolve().parents[1] / f"{sp.stem.lower()}_restore.json" if sp is not None else None
    if rp is not None and rp.exists():
        for t_pin, lane_pin in json.loads(rp.read_text(encoding="utf-8")).get("pins", []):
            for r in mo:
                if abs(float(r[0]) - float(t_pin)) < 0.03:
                    while len(r) < 7:
                        r.append(0)
                    r[6] = 20 + int(lane_pin)
