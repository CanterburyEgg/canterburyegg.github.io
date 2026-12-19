"""Warp setup.

(Moved verbatim from sync_score.process_pair: a post-warp timing rule; runs on the shared namespace.)
"""
import os
from pathlib import Path

from timing import MISSING


def _layout_times(mo, warped):
    """Where each melody note's keys are laid out (index-aligned with melodyNotes): (starts, ends) -- its played start
    and end, except around a note that statements_written_rhythm moved, where the times from before it are used, so
    evening out a repeated statement never re-keys it or turns a hold into a tap (audio-engine.js onLayoutClock). None
    when no note differs."""
    if not isinstance(warped, list) or len(warped) != len(mo):
        return None
    out = [round(float(r[0]), 4) for r in mo]
    ends = [round(float(r[1]), 4) for r in mo]
    moved = 0
    for k, w in enumerate(warped):
        if "rhythm_to" in w and "pre_rhythm_t" in w and abs(out[k] - float(w["rhythm_to"])) < 1e-3:
            out[k] = round(float(w["pre_rhythm_t"]), 4)
            moved += 1
        if "rhythm_end" in w and abs(float(mo[k][1]) - float(w["rhythm_end"])) < 1e-3:
            # (its end too, as it was: the rule trims an end where the next note moved in)
            ends[k] = round(float(w["pre_rhythm_e"]) + (out[k] - float(w.get("pre_rhythm_t", out[k]))), 4)
    if not moved:
        return None
    for k in range(1, len(out)):
        if out[k] <= out[k - 1] + 0.001:
            out[k] = round(out[k - 1] + 0.001, 4)
    return out, ends


def run(ns):
    audio_path = ns.get('audio_path', MISSING)
    chord_hits = ns.get('chord_hits', MISSING)
    chord_notes = ns.get('chord_notes', MISSING)
    compute_macro_profiles = ns.get('compute_macro_profiles', MISSING)
    dt = ns.get('dt', MISSING)
    duration = ns.get('duration', MISSING)
    elev = ns.get('elev', MISSING)
    f = ns.get('f', MISSING)
    impacts = ns.get('impacts', MISSING)
    json = ns.get('json', MISSING)
    macro_10hz = ns.get('macro_10hz', MISSING)
    macro_hz = ns.get('macro_hz', MISSING)
    melody_out = ns.get('melody_out', MISSING)
    mix_rms = ns.get('mix_rms', MISSING)
    out_path = ns.get('out_path', MISSING)
    payload = ns.get('payload', MISSING)
    score_path = ns.get('score_path', MISSING)

    elev, macro_hz, macro_10hz = compute_macro_profiles(mix_rms, dt, duration)

    if out_path is None:
        out_path = audio_path.with_suffix(".cadenza.json")

    payload = {
        "version": 1,
        "generator": "score_dtw_v1",
        "scoreFile": score_path.name,
        "duration": round(duration, 3),
        "elevationProfile": elev,
        "macroHz": macro_hz,
        "macroIntensity": macro_10hz,
        "melodyNotes": melody_out,
        "impacts": impacts,
    }
    if os.environ.get("CM_SECTION") and os.environ.get("CM_SECTION") != "percussion":
        payload["impacts"] = []  # (section charts: recorded drum hits only become taps in the Percussion chart)
        payload["section"] = os.environ["CM_SECTION"]
    elif os.environ.get("CM_SECTION"):
        payload["section"] = "percussion"
        # (the Percussion chart follows the transcribed parts only: no taps from the recording's drum hits -- user, Dec
        # 10, 3:30: the "quarter~ notes before and after" the fill aren't there -- and no ghost keys: "if this is the
        # only ghost note here, we should just do the DFJKJ run")
        payload["impacts"] = []
        payload["ghostNotes"] = False
    _wg = ns.get("warped")
    if isinstance(_wg, list) and len(_wg) == len(melody_out) and any(w.get("is_grace") for w in _wg):
        # (the grace notes full_graces.py added: section charts don't take their timing from them)
        payload["graceTimes"] = [round(float(r[0]), 4) for r, w in zip(melody_out, _wg) if w.get("is_grace")]
    if chord_notes:
        payload["chordNotes"] = chord_notes
    if chord_hits:
        payload["chordHits"] = chord_hits
    if (ns.get("ghost_notes") is False or ns.get("ghost_notes") == "runs") and "ghostNotes" not in payload:
        payload["ghostNotes"] = ns["ghost_notes"]  # (corrections_no_ghosts)
    if ns.get("exact_score"):
        payload["exactScore"] = True  # (corrections_no_ghosts: a hand-made exact score that isn't MusicXML)
    if ns.get("no_ghost_windows"):
        payload["noGhostWindows"] = ns["no_ghost_windows"]  # (corrections_no_ghosts: stretches with no ghost keys)
    if ns.get("counter_notes"):
        payload["counterNotes"] = ns["counter_notes"]  # (counter_notes: the left hand's line in a two-hands passage)
    if ns.get("beat_levels") is not None:
        payload["beatLevels"] = ns["beat_levels"]  # (beat_levels: index-aligned with melodyNotes, for Easy)
    if ns.get("song_end") is not None:
        payload["songEnd"] = round(float(ns["song_end"]), 3)  # (corrections_song_end: the game stops here)
    # (the ghost key policy rate_difficulty.py set -- no ghost keys below a 3 -- carries over a rebuild)
    try:
        _prev = json.load(open(out_path, encoding="utf-8")) if Path(out_path).exists() else {}
    except Exception:
        _prev = {}
    if _prev.get("ghostPolicy"):
        payload["ghostNotes"] = False
        payload["ghostPolicy"] = _prev["ghostPolicy"]
    lt = _layout_times(melody_out, ns.get("warped"))
    if lt is None and isinstance(ns.get("warped"), list) and len(ns["warped"]) != len(melody_out):
        print(f"    !! layout clock: melody {len(melody_out)} vs score rows {len(ns['warped'])}, laid out as played")
    if lt is not None:
        payload["layoutTimes"], payload["layoutEnds"] = lt
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(payload, f, separators=(",", ":"))
    # (the full chart's clock: where each of its notes' score times landed in the recording, for section charts to
    # keep exactly the same timing, endings included -- user, Dec 9: Sevens Upper Winds' "end is egregiously
    # mis-timed", the section's own alignment crammed the last bars that the full chart's rules had placed)
    warped_ = ns.get("warped")
    if not os.environ.get("CM_SECTION") and isinstance(warped_, list) and len(warped_) == len(melody_out):
        lay = lt[0] if lt is not None else [float(r[0]) for r in melody_out]
        # (score time, played time, layout time: the section charts lay their keys out on the full chart's layout clock)
        pairs = sorted({(round(float(w.get("score_start", 0.0)), 4), round(float(r[0]), 4), round(float(l_), 4))
                        for w, r, l_ in zip(warped_, melody_out, lay) if not w.get("is_grace") and w.get("score_start") is not None})
        # (a row with no real score time -- an inserted note left at score 0 -- would put a spike in the clock: a pair
        # that lands far after the next one in the recording is left out; Ride's 1:52.7)
        pairs = [p_ for i_, p_ in enumerate(pairs) if i_ + 1 >= len(pairs) or p_[1] <= pairs[i_ + 1][1] + 0.5]
        tm_path = Path(str(out_path).replace(".cadenza.json", ".timemap.json"))
        with open(tm_path, "w", encoding="utf-8") as f:
            json.dump(pairs, f, separators=(",", ":"))

    if elev is not MISSING:
        ns['elev'] = elev
    if f is not MISSING:
        ns['f'] = f
    if macro_10hz is not MISSING:
        ns['macro_10hz'] = macro_10hz
    if macro_hz is not MISSING:
        ns['macro_hz'] = macro_hz
    if out_path is not MISSING:
        ns['out_path'] = out_path
    if payload is not MISSING:
        ns['payload'] = payload
