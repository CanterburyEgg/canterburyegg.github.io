"""Restore windows (<song>_restore.json, data): notes restored verbatim from an approved chart (e.g. Arabesque 1:00 accelerating

(Moved verbatim from sync_score.process_pair: a post-warp timing rule; runs on the shared namespace.)
"""
from timing import MISSING


def run(ns):
    Path = ns.get('Path', MISSING)
    __file__ = ns.get('__file__', MISSING)
    a_pts = ns.get('a_pts', MISSING)
    json = ns.get('json', MISSING)
    m = ns.get('m', MISSING)
    melody_out = ns.get('melody_out', MISSING)
    np = ns.get('np', MISSING)
    order = ns.get('order', MISSING)
    p = ns.get('p', MISSING)
    pairs = ns.get('pairs', MISSING)
    r = ns.get('r', MISSING)
    rest = ns.get('rest', MISSING)
    restore_path = ns.get('restore_path', MISSING)
    s0r = ns.get('s0r', MISSING)
    s_pts = ns.get('s_pts', MISSING)
    score_path = ns.get('score_path', MISSING)
    to_score = ns.get('to_score', MISSING)
    w = ns.get('w', MISSING)
    warped = ns.get('warped', MISSING)
    wins = ns.get('wins', MISSING)

    # Restore windows (<song>_restore.json, data): windows where the user preferred the chart approved before the 2026-11
    # rebuild, e.g. Arabesque's (1:00 accelerating
    # figure, 1:09 & 2:40 low line, 2:14 horns, 2:30 woodwind lick landing, 3:27 horn figure) take those notes verbatim.
    restore_path = Path(__file__).with_name(f"{score_path.stem.lower()}_restore.json")
    # (a section build also takes the song's restore windows where it plays the full chart's line there: 60%+ of its
    # notes in the window are the restored notes -- Arabesque Upper Winds 1:00, the flute's accelerating figure, and
    # 2:30, the woodwind run; user, Dec 16: "Didn't follow the chart, where the flute plays this pattern multiple more
    # times"; "this run feels jumpy ... I don't think it lines up properly")
    import os as _os
    song_rp = Path(__file__).with_name(f"{score_path.stem.lower().split('.')[0]}_restore.json")
    # (not for a band transcription's sections: the full chart's restored line is the orchestra's, approved on old timing,
    # and a minute-long window copied whole brought another section's figure and stale times in -- Mercury Upper Winds
    # 2:14, the bassoons' figure, and 2:18, "horridly mis-timed"; user, Dec 22)
    try:
        import sections as _sec0
        _band = score_path.stem.lower().split(".")[0] in _sec0.BAND_STRINGS
    except Exception:  # noqa: BLE001
        _band = False
    if _os.environ.get("CM_SECTION") and not _band and song_rp.exists() and song_rp != restore_path and len(warped) == len(melody_out):
        srest = json.loads(song_rp.read_text(encoding="utf-8"))
        take_w, take_n = [], []
        for a0, a1 in srest.get("windows", []):
            mine = [mm for mm in melody_out if a0 <= float(mm[0]) < a1]
            theirs = [r_ for r_ in srest.get("notes", []) if a0 <= float(r_[0]) < a1]
            hit = sum(1 for mm in mine if any(abs(float(mm[0]) - float(r_[0])) < 0.15 and int(mm[2]) % 12 == int(r_[2]) % 12 for r_ in theirs))
            same = sum(1 for mm in mine if any(abs(float(mm[0]) - float(r_[0])) < 0.15 and int(mm[2]) == int(r_[2]) for r_ in theirs))
            # (and in the same register, mostly: Low Winds doubling the horns' 3:27 figure two octaves down isn't the line)
            # (and about as busy as the restored line: a few held horn notes in Mercury's minute-long 1:20-2:20 window
            # matched its dense run by chance and took it all -- Mercury Upper Brass, Dec 21)
            if len(mine) >= 4 and hit >= 0.6 * len(mine) and same >= 0.5 * hit and len(mine) >= 0.5 * len(theirs):
                take_w.append([a0, a1])
                take_n += theirs
                print(f"    -> section plays the full chart's restored line at {a0:.1f}-{a1:.1f}s: {len(theirs)} notes")
        if take_w:
            # (but not over the section's plan by ear: its planned bars keep the plan -- Mercury Upper Winds 1:27 / 1:59 /
            # 2:04, inside the 1:20-2:20 window; user, Dec 22: the bells-only figure, the flutes' long notes, the drop-out)
            try:
                import sections as _sec
                import meter_grid as _mg
                _song = score_path.stem.lower().split(".")[0]
                _plan = _sec.load_plan(_song).get(_os.environ.get("CM_SECTION"), [])
                _ap = ns.get("audio_path")
                _tmf = Path(str(_ap)).with_suffix(".timemap.json") if _ap is not None else None
                _tmf = _tmf if _tmf is not None and _tmf.exists() else None
                _pairs = json.loads(_tmf.read_text(encoding="utf-8")) if _tmf else []
                _S = [p_[0] for p_ in _pairs]
                _A = [p_[1] for p_ in _pairs]
                _grid = _mg.grid()
                spans = []
                if _plan and _pairs and _grid:
                    for pa, pb, _part in _plan:
                        sa = _sec._pos_to_sec(pa, _grid) - 0.02
                        sb = _sec._pos_to_sec(pb, _grid, end="." not in pb) - 0.02
                        spans.append((float(np.interp(sa, _S, _A)), float(np.interp(sb, _S, _A))))
                if spans:
                    cut_w = []
                    for a0, a1 in take_w:
                        segs = [[a0, a1]]
                        for sa, sb in spans:
                            nxt = []
                            for x0, x1 in segs:
                                if sb <= x0 or sa >= x1:
                                    nxt.append([x0, x1])
                                    continue
                                if sa > x0:
                                    nxt.append([x0, sa])
                                if sb < x1:
                                    nxt.append([sb, x1])
                            segs = nxt
                        cut_w += [s_ for s_ in segs if s_[1] - s_[0] > 0.05]
                    take_n = [r_ for r_ in take_n if any(x0 <= float(r_[0]) < x1 for x0, x1 in cut_w)]
                    take_w = cut_w
            except Exception as _e:  # noqa: BLE001
                print(f"    !! restore windows vs plan: {_e}")
            own = json.loads(restore_path.read_text(encoding="utf-8")) if restore_path.exists() else {"windows": [], "notes": []}
            merged = dict(own, windows=own.get("windows", []) + take_w, notes=own.get("notes", []) + take_n)
            import tempfile as _tf
            _tmp = Path(_tf.gettempdir()) / f"{score_path.stem.lower()}_restore.merged.json"
            _tmp.write_text(json.dumps(merged), encoding="utf-8")
            restore_path = _tmp
    if restore_path.exists() and len(warped) == len(melody_out):
        rest = json.loads(restore_path.read_text(encoding="utf-8"))
        wins = rest.get("windows", [])
        a_pts = np.array([float(m[0]) for m in melody_out])
        s_pts = np.array([float(w["score_start"]) for w in warped])
        order = np.argsort(a_pts)
        to_score = lambda t: float(np.interp(t, a_pts[order], s_pts[order]))
        pairs = [(m, w) for m, w in zip(melody_out, warped) if not any(a0 <= float(m[0]) < a1 for a0, a1 in wins)]
        for r in rest["notes"]:
            s0r = to_score(float(r[0]))
            pairs.append(
                (
                    list(r),
                    {
                        "start": float(r[0]),
                        "end": float(r[1]),
                        "midi": int(r[2]),
                        "staff": "Restored (approved chart)",
                        "score_start": s0r,
                        "score_dur": max(0.01, to_score(float(r[1])) - s0r),
                    },
                )
            )
        pairs.sort(key=lambda p: float(p[0][0]))
        melody_out = [p[0] for p in pairs]
        warped = [p[1] for p in pairs]
        print(f"    -> restored {len(rest['notes'])} approved notes in {len(wins)} windows")

    if a_pts is not MISSING:
        ns['a_pts'] = a_pts
    if m is not MISSING:
        ns['m'] = m
    if melody_out is not MISSING:
        ns['melody_out'] = melody_out
    if order is not MISSING:
        ns['order'] = order
    if p is not MISSING:
        ns['p'] = p
    if pairs is not MISSING:
        ns['pairs'] = pairs
    if r is not MISSING:
        ns['r'] = r
    if rest is not MISSING:
        ns['rest'] = rest
    if restore_path is not MISSING:
        ns['restore_path'] = restore_path
    if s0r is not MISSING:
        ns['s0r'] = s0r
    if s_pts is not MISSING:
        ns['s_pts'] = s_pts
    if to_score is not MISSING:
        ns['to_score'] = to_score
    if w is not MISSING:
        ns['w'] = w
    if warped is not MISSING:
        ns['warped'] = warped
    if wins is not MISSING:
        ns['wins'] = wins
