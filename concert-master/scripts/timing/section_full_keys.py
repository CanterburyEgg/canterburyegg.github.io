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
    n = 0
    k = 0
    while k < len(mo):
        if hits[k] is None:
            k += 1
            continue
        e = k
        while e + 1 < len(mo) and hits[e + 1] is not None and hits[e + 1] == hits[e] + 1:
            e += 1
        q0 = hits[k]
        # (the full chart's note before is the section's too, or the run starts a new line there: a breath before it,
        # or a leap of more than a 5th into it -- Ride Upper Winds 1:52, the jump down into the low climb)
        joins_with = q0 == 0 or (q0 - 1) in shared_idx or fk[q0][0] - fk[q0 - 1][0] >= 0.5 \
            or abs(int(fk[q0][2]) - int(fk[q0 - 1][2])) > 7
        if joins_with:
            for kk in range(k, e + 1):
                r = mo[kk]
                if len(r) > 6 and r[6]:
                    continue  # (a key the section already pins -- its restore pins -- stays)
                while len(r) < 7:
                    r.append(0)
                r[6] = 20 + int(fk[hits[kk]][1])
                n += 1
        k = e + 1
    print(f"    -> keys from the full chart: {n} shared notes pinned")
