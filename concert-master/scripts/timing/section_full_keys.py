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
    n = 0
    for r in mo:
        t = float(r[0])
        i = bisect.bisect_left(ts, t - 0.03)
        hit = next((f for f in fk[i:i + 6] if abs(f[0] - t) <= 0.03 and int(f[2]) == int(r[2])), None)
        if hit is None or (len(r) > 6 and r[6]):
            continue  # (a key the section already pins -- its restore pins -- stays)
        while len(r) < 7:
            r.append(0)
        r[6] = 20 + int(hit[1])
        n += 1
    print(f"    -> keys from the full chart: {n} shared notes pinned")
