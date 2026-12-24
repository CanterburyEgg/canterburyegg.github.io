"""Sections playing in unison share keys (user, Dec 17, Arabesque Upper Brass 4:15: "Don't the upper winds have this
section? ... why doesn't this match?"). Where a section plays the same notes at the same moment as a section chart the
user has already locked (scripts/locked_sections.json) -- within 30 ms, same notes (or the same line an octave away),
three or more in a row -- each of those notes is pinned to the locked chart's key (a one-off pin, 20 + key; ghost keys S / L as 24 / 25).
Runs after section_full_keys: a key the section already pins (from the full chart, a restore) stays.
Not for the Percussion chart.
"""
import bisect
import json
import os
from pathlib import Path

from timing.section_full_keys import JSC, full_keys

LOCKED = Path(__file__).resolve().parents[1] / "locked_sections.json"


def sibling_pins(mo, audio_path, sec, engine):
    """Pins mo (melody rows, sorted by time) in place; returns the number pinned."""
    if not LOCKED.exists() or not Path(JSC).exists():
        return 0
    song = Path(audio_path).stem
    order = json.loads(LOCKED.read_text(encoding="utf-8")).get(song, [])
    # (a locked section rebuilt for a fix only takes keys from sections locked before it -- the list is in lock order --
    # never from ones locked after it, which were keyed against it: Mercury Upper Brass, rebuilt after Upper Winds was
    # locked, would have copied Upper Winds' keys an octave up onto L ghost keys)
    if sec in order:
        order = order[:order.index(sec)]
    locked = [s for s in order if s != sec and s != "percussion"]
    n = 0
    for sib in locked:
        side = Path(audio_path).with_name(f"{song}.{sib}.cadenza.json")
        if not side.exists():
            continue
        sk = sorted(full_keys(engine, side))
        ts = [r[0] for r in sk]
        hits = []
        for r in mo:
            t = float(r[0])
            i = bisect.bisect_left(ts, t - 0.03)
            hits.append(next((q for q in range(i, min(i + 6, len(sk)))
                              if abs(sk[q][0] - t) <= 0.03 and int(sk[q][2]) % 12 == int(r[2]) % 12), None))
        k = 0
        while k < len(mo):
            if hits[k] is None:
                k += 1
                continue
            e = k
            # (the same line: each note the same distance from the locked chart's -- an octave apart is fine, but the
            # shape has to match)
            off = lambda q: int(sk[hits[q]][2]) - int(mo[q][2])
            while e + 1 < len(mo) and hits[e + 1] is not None and hits[e + 1] == hits[e] + 1 and off(e + 1) == off(k):
                e += 1
            # (where the line meets the notes either side of it, it has to move the same way in both charts -- else
            # the section's own octave jump would get the locked chart's step: Arabesque Upper Brass 5:16)
            def same_way(a, b):
                if a < 0 or b >= len(mo) or hits[a] is None or hits[b] is None or float(mo[b][0]) - float(mo[a][0]) > 0.6:
                    return True
                sa = (int(mo[b][2]) > int(mo[a][2])) - (int(mo[b][2]) < int(mo[a][2]))
                sb = (int(sk[hits[b]][2]) > int(sk[hits[a]][2])) - (int(sk[hits[b]][2]) < int(sk[hits[a]][2]))
                return sa == sb
            if e - k >= 2 and same_way(k - 1, k) and same_way(e, e + 1):
                for kk in range(k, e + 1):
                    r = mo[kk]
                    if len(r) > 6 and r[6]:
                        continue
                    while len(r) < 7:
                        r.append(0)
                    r[6] = 20 + int(sk[hits[kk]][1])
                    n += 1
            k = e + 1
    return n


def run(ns):
    sec = os.environ.get("CM_SECTION")
    if not sec or sec == "percussion":
        return
    mo, audio_path = ns.get("melody_out"), ns.get("audio_path")
    if not isinstance(mo, list) or audio_path is None:
        return
    engine = Path(__file__).resolve().parents[2] / "audio-engine.js"
    n = sibling_pins(mo, audio_path, sec, engine)
    if n:
        print(f"    -> keys from locked sections playing the same notes: {n} pinned")
