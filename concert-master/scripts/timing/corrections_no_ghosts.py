"""<song>_corrections.json "ghost_notes": false -- the song never uses the ghost keys S / L (Mars, by the user's call,
Nov 18); written to the sidecar as ghostNotes: false, which turns the engine's ghost rules off (quick five-note rips
play on D F J K instead: quickRipsFourKeys)."""
import json
import os
from pathlib import Path


def run(ns):
    sp = ns.get("score_path")
    if sp is None:
        return
    f = Path(__file__).resolve().parents[1] / f"{sp.stem.lower()}_corrections.json"
    # (a section chart follows its song's ghost-key calls -- no ghost keys where the full chart has none -- unless its
    # own corrections file says otherwise: Mercury Low Winds 2:47 on, user, Dec 24: "why are there ghost notes in this
    # section, didn't I turn those off for the main chart")
    ap = ns.get("audio_path")
    if ap is not None and os.environ.get("CM_SECTION"):
        song_f = Path(__file__).resolve().parents[1] / f"{Path(ap).stem.lower()}_corrections.json"
        own = json.loads(f.read_text(encoding="utf-8")) if f.exists() else {}
        if song_f.exists() and song_f != f and not any(k in own for k in ("ghost_notes", "no_ghosts")):
            f = song_f
    g = json.loads(f.read_text(encoding="utf-8")).get("ghost_notes") if f.exists() else None
    if g is False or g == "runs":
        ns["ghost_notes"] = g
    # ("no_ghosts": [{"from": audio s, "to": audio s, "why": ...}] -- stretches with no ghost keys even where the song
    # has them: Mercury's triplet section, "I would like no ghost notes in this section")
    w = json.loads(f.read_text(encoding="utf-8")).get("no_ghosts", []) if f.exists() else []
    if w:
        ns["no_ghost_windows"] = [[float(x["from"]), float(x["to"])] for x in w]
    # ("exact_score": true -- the score's rhythm and lines can be trusted note for note even though it isn't MusicXML:
    # Sea Shanty II's arranged MIDI, laid out by hand from the piano score and the user's taps)
    if f.exists() and json.loads(f.read_text(encoding="utf-8")).get("exact_score"):
        ns["exact_score"] = True
