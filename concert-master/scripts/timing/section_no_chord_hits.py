"""A section's 'no_chord_hits' corrections, [[from, to], ...] audio seconds (scripts/<song>.<section>_corrections.json):
no chords struck there -- a section's held notes under another section's figures stay single keys (Mercury Low Winds
1:44-1:48 and 2:02-2:08, the low holds under the horns; user, Dec 23, 1:48: "whattttt is this lol"; 2:04: "I should be
on the low notes below them"). Runs last, after every pass that adds chord hits.
"""
import json
import os
from pathlib import Path


def run(ns):
    sec, ap = os.environ.get("CM_SECTION"), ns.get("audio_path")
    hits = ns.get("chord_hits")
    if not sec or ap is None or not isinstance(hits, list):
        return
    cf = Path(__file__).resolve().parents[1] / f"{Path(ap).stem.lower()}.{sec}_corrections.json"
    if not cf.exists():
        return
    wins = json.loads(cf.read_text(encoding="utf-8")).get("no_chord_hits", [])
    if not wins:
        return
    t = lambda h: float(h[0] if isinstance(h, (list, tuple)) else h.get("time", -1))
    before = len(hits)
    hits[:] = [h for h in hits if not any(a <= t(h) < b for a, b in wins)]
    if len(hits) != before:
        print(f"    -> chord hits left out by ear: {before - len(hits)}")
