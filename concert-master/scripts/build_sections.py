"""build_sections.py <song> [section ...]: build a song's section charts (sections.py) into audio/<song>.<section>.cadenza.json.

With no sections named, builds every section the song's score has parts for (plus Percussion). Uses the same recording and score as the full chart (verify_rebuild_locked.BUILD_INPUTS).
"""
import subprocess
import sys
from pathlib import Path

import verify_rebuild_locked as vrl
import sections as sec_mod

ROOT = Path(__file__).resolve().parent.parent


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    song = sys.argv[1]
    audio_name, score_name = vrl.BUILD_INPUTS[song]
    audio, score = ROOT / "audio" / audio_name, ROOT / "scores" / score_name
    wanted = sys.argv[2:]
    if not wanted:
        import sync_score as ss
        staves, _ = ss.consolidate_and_harmonize_staves(ss.load_any_score(score))
        wanted = sec_mod.sections_for(staves)
        if "percussion" not in wanted:
            wanted.append("percussion")  # (the drum part alone makes a Percussion chart)
    for sec in wanted:
        out = ROOT / "audio" / f"{song}.{sec}.cadenza.json"
        res = subprocess.run([sys.executable, str(ROOT / "scripts" / "sync_score.py"), str(audio), str(score), "-o", str(out),
                              "--section", sec], cwd=ROOT, capture_output=True, text=True)
        tail = [ln for ln in res.stdout.splitlines() if "tune sharing" in ln or "Selected" in ln or "Saved" in ln]
        print(f"{sec}: exit {res.returncode}")
        for ln in tail:
            print("  " + ln.strip())
        if res.returncode:
            print("\n".join(res.stderr.strip().splitlines()[-6:]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
