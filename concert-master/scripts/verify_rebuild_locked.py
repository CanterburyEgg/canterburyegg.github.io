#!/usr/bin/env python3
"""
Rebuild check for the locked Concert Master songs.

`verify_completed_songs.py` only re-runs the engine on the *stored* sidecars, so a change to the score pipeline
(sync_score.py, a timing pass, a corrections reader) can break a locked song without anyone noticing until that
song is rebuilt. This script rebuilds every locked song from its recording + score + corrections into a scratch
folder (the stored sidecars are never touched), runs the engine on each rebuilt sidecar and diffs the playable
notes against the locked baseline, with the same section-by-section report as the stored-sidecar check.

Usage (from concert-master/, with the Python that has the pipeline's dependencies):
  python scripts/verify_rebuild_locked.py                 # rebuild and check every locked song
  python scripts/verify_rebuild_locked.py mars jupiter    # only these songs
  python scripts/verify_rebuild_locked.py --keep DIR      # keep the rebuilt sidecars in DIR for a closer look
"""

import argparse
import hashlib
import json
import subprocess
import sys
import tempfile
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_completed_songs as vcs  # noqa: E402

ROOT_DIR = vcs.ROOT_DIR
SYNC_SCORE = ROOT_DIR / "scripts" / "sync_score.py"

# How each locked song is built: the recording and score its stored sidecar came from (the sidecar's own
# output name is the recording's stem + .cadenza.json, and its "scoreFile" field names the score).
BUILD_INPUTS = {
    "arabesque": ("arabesque.mp3", "arabesque.pdf"),
    "sevens": ("sevens.mp3", "sevens.pdf"),
    "ride": ("ride.mp3", "ride.pdf"),
    "what-we-do": ("what-we-do.ogg", "what-we-do.pdf"),
    "sound-of-guthix": ("sound-of-guthix.ogg", "sound-of-guthix.pdf"),
    "jupiter": ("jupiter.ogg", "jupiter.mxl"),
    "mars": ("mars.ogg", "mars.mxl"),
    "mercury": ("mercury.ogg", "mercury.mxl"),
    "gnome-village-2": ("gnome-village-2.ogg", "gnome-village-2.mxl"),
    "sea-shanty-2": ("sea-shanty-2.ogg", "sea-shanty-2-arranged.mid"),
}


def rebuild(song_id: str, out_dir: Path):
    """Rebuilds one song into out_dir. Returns (sidecar path or None, problem text or None, seconds)."""
    audio_name, score_name = BUILD_INPUTS[song_id]
    audio = ROOT_DIR / "audio" / audio_name
    score = ROOT_DIR / "scores" / score_name
    missing = [str(p.relative_to(ROOT_DIR)) for p in (audio, score) if not p.exists()]
    if missing:
        return None, f"can't rebuild, missing {', '.join(missing)} (recordings and some scores aren't in git)", 0.0
    out = out_dir / f"{song_id}.cadenza.json"
    t0 = time.time()
    res = subprocess.run(
        [sys.executable, str(SYNC_SCORE), str(audio), str(score), "-o", str(out)],
        cwd=ROOT_DIR, capture_output=True, text=True,
    )
    dt = time.time() - t0
    if res.returncode != 0 or not out.exists():
        tail = "\n".join((res.stderr or res.stdout).strip().splitlines()[-8:])
        return None, f"build failed (exit {res.returncode}):\n{tail}", dt
    return out, None, dt


def main():
    parser = argparse.ArgumentParser(description="Rebuild the locked songs from scratch and check them against the baseline.")
    parser.add_argument("songs", nargs="*", help="song ids to check (default: every locked song)")
    parser.add_argument("--keep", metavar="DIR", help="keep the rebuilt sidecars in DIR")
    args = parser.parse_args()

    locked = {sid: (title, path) for sid, title, path in vcs.COMPLETED_SONGS}
    unknown = [s for s in args.songs if s not in locked]
    if unknown:
        print(f"Not locked songs: {', '.join(unknown)}. Locked: {', '.join(locked)}")
        return 2
    no_inputs = [s for s in locked if s not in BUILD_INPUTS]
    if no_inputs:
        print(f"⚠️  No build inputs listed for {', '.join(no_inputs)}: add them to BUILD_INPUTS.")
        return 2
    songs = args.songs or list(locked)
    baseline = json.loads(vcs.BASELINE_PATH.read_text(encoding="utf-8"))

    if args.keep:
        out_dir = Path(args.keep).resolve()
        out_dir.mkdir(parents=True, exist_ok=True)
        tmp = None
    else:
        tmp = tempfile.TemporaryDirectory(prefix="cm_rebuild_")
        out_dir = Path(tmp.name)

    changed, skipped = [], []
    try:
        for sid in songs:
            title, stored_path = locked[sid]
            print(f"\n▶ Rebuilding {title} ...", flush=True)
            out, problem, dt = rebuild(sid, out_dir)
            if problem:
                print(f"⚠️  {title}: {problem}")
                (skipped if "missing" in problem else changed).append(sid)
                continue
            raw = out.read_bytes()
            same_bytes = raw == stored_path.read_bytes()
            entry = {
                "title": title,
                "sidecar_sha256": hashlib.sha256(raw).hexdigest(),
                "mode": f"{vcs.AUDIT_KEY_MODE}:{vcs.AUDIT_DENSITY}",
                "notes": vcs.build_chart_via_jsc(out, key_mode=vcs.AUDIT_KEY_MODE, density=vcs.AUDIT_DENSITY),
            }
            base = baseline.get(sid)
            if base is None:
                print(f"⚠️  {title}: missing from the baseline")
                changed.append(sid)
                continue
            print(f"   built in {dt:.0f}s; rebuilt sidecar {'matches the stored one byte for byte' if same_bytes else 'differs from the stored one'}")
            # (judge the playable notes only: the stored sidecar's hash is the stored-sidecar check's business)
            if vcs.diff_song(sid, dict(base, sidecar_sha256=entry["sidecar_sha256"]), entry):
                changed.append(sid)
    finally:
        if tmp is not None:
            tmp.cleanup()

    print("\n" + "=" * 60)
    ok = [s for s in songs if s not in changed and s not in skipped]
    print(f"Rebuilt and unchanged: {len(ok)}/{len(songs)}" + (f"  ({', '.join(ok)})" if ok and len(ok) < len(songs) else ""))
    if skipped:
        print(f"Not rebuilt (inputs missing): {', '.join(skipped)}")
    if changed:
        print(f"CHANGED or failed: {', '.join(changed)}")
        print("A rebuild no longer reproduces these locked charts. Find the cause before rebuilding them for real.")
        return 1
    return 0 if not skipped else 3


if __name__ == "__main__":
    sys.exit(main())
