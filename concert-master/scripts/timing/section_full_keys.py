"""Section charts take the full chart's keys where they play the full chart's notes (user, Dec 10: "parts match the
main chart when they're playing the same notes"; Ride Upper Winds 1:51, "Why am I not just playing what's in the OG
chart?"). After the section's notes are on the full chart's clock (section_full_timing), each one the full chart also
plays -- same moment (within 30 ms), same pitch -- is pinned to the full chart's key for it (a one-off pin, 20 + key;
the ghost keys S / L as 24 / 25). The section's own notes are laid out around them. The full chart's keys come from the
live engine (macOS JavaScriptCore), Hard, 4 keys. A section's own 'keys' corrections still win (corrections_keys runs
later). Not for the Percussion chart (its drum keys are its own).
"""
import json
import os
import re
import subprocess
import tempfile
from pathlib import Path

JSC = "/System/Library/Frameworks/JavaScriptCore.framework/Versions/Current/Helpers/jsc"


def full_keys(engine, sidecar):
    src = re.sub(r"^export ", "", engine.read_text(encoding="utf-8"), flags=re.M)
    src += ("\nconst sc=JSON.parse(readFile(" + json.dumps(str(sidecar)) + "));"
            "const ch=buildChart(hydrateSidecarFeatures(sc,null),{keyMode:'4k',density:'more'});"
            "print(JSON.stringify(ch.notes.filter(n=>!n.isChordPartner&&n.lane>=0).map(n=>[+n.time.toFixed(4),n.lane,n.midi])));")
    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False) as f:
        f.write(src)
        path = f.name
    try:
        out = subprocess.run([JSC, path], capture_output=True, text=True, timeout=120).stdout.strip().splitlines()
        return json.loads(out[-1]) if out else []
    finally:
        os.unlink(path)


def run(ns):
    sec = os.environ.get("CM_SECTION")
    if not sec or sec == "percussion" or not Path(JSC).exists():
        return
    mo, audio_path = ns.get("melody_out"), ns.get("audio_path")
    if not isinstance(mo, list) or audio_path is None:
        return
    full = audio_path.with_suffix(".cadenza.json")
    engine = Path(__file__).resolve().parents[2] / "audio-engine.js"
    if not full.exists() or not engine.exists():
        return
    fk = full_keys(engine, full)
    if not fk:
        return
    fk.sort()
    ts = [r[0] for r in fk]
    # (a grace note the full chart leaves out -- its rip trimmed to end on its note -- goes from the section too, so the
    # rip reads the same: Sevens' last chord, D F J K; user, Dec 10: "is the rip in the main chart FDFJK? I thought it
    # skipped that note and was just DFJK")
    gtimes = [float(t) for t in json.loads(full.read_text(encoding="utf-8")).get("graceTimes", [])]
    warped = ns.get("warped")
    if gtimes and isinstance(warped, list) and len(warped) == len(mo):
        drop = [k for k, r in enumerate(mo)
                if any(abs(float(r[0]) - g) < 0.03 for g in gtimes)
                and not any(abs(f[0] - float(r[0])) < 0.03 for f in fk)]
        for k in reversed(drop):
            del mo[k]
            del warped[k]
        if drop:
            print(f"    -> grace notes the full chart leaves out, dropped: {len(drop)}")
    import bisect
    # (only where the section comes in with the full chart: a stretch of shared notes is pinned when the full chart's
    # note just before it is the section's too, or there is a breath before it -- a section that joins a full-chart line
    # partway through lays the line out from where it joins; user, Dec 10, Sevens Upper Brass 0:30: the horns take
    # the climb from its third note, and the full chart's keys for it wrapped, "WAY worse")
    hits = []
    for r in mo:
        t = float(r[0])
        i = bisect.bisect_left(ts, t - 0.03)
        hits.append(next((q for q in range(i, min(i + 6, len(fk))) if abs(fk[q][0] - t) <= 0.03 and int(fk[q][2]) == int(r[2])), None))
    shared_idx = {h for h in hits if h is not None}
    try:
        import meter_grid
        _downbeats = [float(g[0]) for g in meter_grid.grid()]
    except Exception:
        _downbeats = []
    _fk_windows = []
    _sp = ns.get("score_path")
    _cf = Path(__file__).resolve().parents[1] / f"{_sp.stem.lower()}_corrections.json" if _sp is not None else None
    if _cf is not None and _cf.exists():
        _fk_windows = [tuple(w) for w in json.loads(_cf.read_text(encoding="utf-8")).get("full_keys", [])]
    n = 0
    k = 0
    while k < len(mo):
        if hits[k] is None:
            k += 1
            continue
        e = k
        while e + 1 < len(mo) and hits[e + 1] is not None and hits[e + 1] == hits[e] + 1:
            e += 1
        e_next = e + 1  # (where the next stretch starts, even if this one's tail goes unpinned)
        q0 = hits[k]
        # (the full chart's note before is the section's too, or the run starts a new line there: a breath before it,
        # or a leap of more than a 5th into it -- Ride Upper Winds 1:52, the jump down into the low climb)
        joins_with = q0 == 0 or (q0 - 1) in shared_idx or fk[q0][0] - fk[q0 - 1][0] >= 0.5 \
            or abs(int(fk[q0][2]) - int(fk[q0 - 1][2])) > 7
        # (or the section takes up the line at a bar line, from another part of its own -- its own figure just ended:
        # user, Dec 11, Ride Upper Brass 2:23, the trumpets' C C C C G F then Trumpet 3's tune G B-flat C A, keyed J K K J
        # where the full chart has F J K F; "LGTM")
        if not joins_with and k > 0 and isinstance(warped, list) and len(warped) == len(mo) and _downbeats:
            w0, wp = warped[k], warped[k - 1]
            if w0.get("staff") and wp.get("staff") and w0["staff"] != wp["staff"] and \
                    any(abs(float(w0.get("score_start", -9)) - g) < 0.03 for g in _downbeats):
                joins_with = True
        # (latching keeps the shape at its edges: the section's own note just before / after the stretch must still be
        # able to move the way it moves -- a step one key that way, a leap two or more -- from the full chart's key;
        # else the stretch isn't latched and the section lays it out itself. User, Dec 11: "latching to the chart moves
        # jumps of 1 key to either 2+ keys or 0 keys")
        def room(lane, iv, before):
            # (iv: the interval from the earlier note to the later one; before: the section note comes before the stretch)
            if iv == 0:
                return True
            need = 1 if abs(iv) <= 4 else 2
            up = iv > 0
            if before:  # (the outside note sits on the far side of the stretch's first key)
                return lane - need >= 0 if up else lane + need <= 3
            return lane + need <= 3 if up else lane - need >= 0
        if joins_with and k > 0 and hits[k - 1] is None and float(mo[k][0]) - float(mo[k - 1][0]) < 0.6:
            lane0 = int(fk[hits[k]][1])
            # (except straight after a rip's top note: the next note may take the same far key -- user, Dec 10, Ride
            # 2:55, "the two notes back-to-back on K feel better to me"; Dec 11, the first rip at 2:51 "same as the
            # second one")
            rip_top = k >= 3 and all(int(mo[i][2]) < int(mo[i + 1][2]) and float(mo[i + 1][0]) - float(mo[i][0]) < 0.15
                                     for i in range(k - 3, k - 1)) and lane0 in (0, 3) \
                and (lane0 == 3) == (int(mo[k - 1][2]) > int(mo[k - 2][2]))
            if lane0 <= 3 and not rip_top and not room(lane0, int(mo[k][2]) - int(mo[k - 1][2]), True):
                joins_with = False
        # (a leap of more than a 5th out of the stretch starts a new line, like one into it: no room needed -- Ride Upper
        # Brass 0:23.8, the horns come in an octave under the trumpets' falling eighths)
        if joins_with and e + 1 < len(mo) and hits[e + 1] is None and float(mo[e + 1][0]) - float(mo[e][0]) < 0.6 \
                and abs(int(mo[e + 1][2]) - int(mo[e][2])) <= 7:
            lane1 = int(fk[hits[e]][1])
            if lane1 <= 3 and not room(lane1, int(mo[e + 1][2]) - int(mo[e][2]), False):
                # (only the stretch's last notes lose the full chart's keys, back to where the note after it has room
                # -- not the whole stretch: user, Dec 11, Ride Upper Brass 0:22, the trumpets' falling eighths before the
                # horns come in low)
                e0 = e

                def tail_fits(ee):
                    # (from the last pinned key, every note after it to the one past the stretch moves the way it moves:
                    # a step one key, a leap two, a repeat none)
                    pos = int(fk[hits[ee]][1])
                    if pos > 3:
                        return False
                    for q in range(ee, e0 + 1):
                        iv = int(mo[q + 1][2]) - int(mo[q][2])
                        pos += (0 if iv == 0 else (1 if abs(iv) <= 4 else 2)) * (1 if iv > 0 else -1)
                        if pos < 0 or pos > 3:
                            return False
                    return True
                while e > k and not tail_fits(e):
                    e -= 1
                if (e == k and not tail_fits(e)) or e - k < 2:
                    joins_with = False
                    e = e0
        # (a section coming in from a rest where the full chart's keys wrap -- its line carried on from notes this
        # section doesn't play, so its first step goes the wrong way on the keys -- lays its own keys out: Mercury Upper
        # Winds 0:02.7, the woodwinds' first run, K D F after the bassoons' figure in the full chart; user, Dec 21: "why
        # does the first run start KDF and not DFJ?")
        if joins_with and e > k and not os.environ.get("CM_NO_WRAP_ENTRY") and \
                (k == 0 or float(mo[k][0]) - float(mo[k - 1][1]) >= 0.3):
            iv0 = int(mo[k + 1][2]) - int(mo[k][2])
            dl0 = int(fk[hits[k + 1]][1]) - int(fk[hits[k]][1])
            if iv0 * dl0 < 0 and max(int(fk[hits[k]][1]), int(fk[hits[k + 1]][1])) <= 3:
                joins_with = False
        # (a section's 'full_keys' corrections, [[from, to], ...] audio seconds: there the section takes the full chart's
        # keys for every note it shares, whatever the rules above say -- Mercury Upper Winds 2:50 / 3:04, the woodwinds'
        # lines keyed apart from the full chart's; user, Dec 22: "the key jump in a run early on, etc. Just go through and
        # clean that up")
        if _fk_windows and any(a0 <= float(mo[k][0]) < a1 for a0, a1 in _fk_windows):
            joins_with = True
        # (a stretch that starts before a window still takes the full chart's keys inside it -- Mercury Upper Winds
        # 3:35.1, the second E-flat B-flat G inside one long shared stretch from 3:30.7)
        _only_win = False
        if not joins_with and _fk_windows and any(any(a0 <= float(mo[kk][0]) < a1 for a0, a1 in _fk_windows)
                                                  for kk in range(k, e + 1)):
            joins_with = _only_win = True
        if joins_with:
            for kk in range(k, e + 1):
                if _only_win and not any(a0 <= float(mo[kk][0]) < a1 for a0, a1 in _fk_windows):
                    continue
                r = mo[kk]
                if len(r) > 6 and r[6]:
                    continue  # (a key the section already pins -- its restore pins -- stays)
                while len(r) < 7:
                    r.append(0)
                r[6] = 20 + int(fk[hits[kk]][1])
                n += 1
        k = e_next
    print(f"    -> keys from the full chart: {n} shared notes pinned")
