"""Build a Family Connect deck from a hand-written text source (no slides needed).

Source: scripts/family_connect/text_decks/<name>.json
  {"title": "Family Connect (Occasion)", "rounds": [...], "credits": [...]}
  Round: {"type": "connections" | "sequences" | "wall", "label": "...", "questions": [...]}
  Question (connections/sequences):
    {"clues": [<clue>, x4], "answer": "...", "music": true?, "glyph": "Sacred cow"?}
    clue = "plain text"
         | {"text": "...", "solution": "text shown after the answer is revealed"}
         | {"image": "file.jpg"}            (file lives in img/family_connect/<slug>/)
         | {"title": "...", "artist": "..."} (music clue; Spotify preview looked up)
    For sequences, an "eg": true on the 4th clue marks it as an example answer.
  Question (wall): {"groups": [{"answer": "...", "items": [x4]}, x4], "glyph": "..."?, "topRow": [up to 4 items]?}
    topRow pins those tiles across the top of the opening layout; the rest shuffle.

Output: jsons/family_connect/<slug>.json, plus index.json and deck_names.json entries.
Usage: python3 scripts/family_connect/build_text_deck.py christmas-2026
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import import_deck as imp  # reuse slugify, Spotify lookup, deck naming

ROOT = imp.ROOT
SRC_DIR = Path(__file__).resolve().parent / "text_decks"

BOARD = [
    ("𓊛", "boat"), ("𓅇", "falcon in boat"), ("𓃳", "oryx with irrigation system"),
    ("𓆒", "horned viper escaping enclosure"), ("𓈓", "three grains"), ("𓃕", "sacred cow"),
    ("𓈝", "pool with legs"), ("𓊜", "boat upside down"), ("𓅜", "northern bald ibis"),
    ("𓆋", "crocodile on shrine"),
]
WALL_BOARD = [BOARD[0], BOARD[1], BOARD[6], BOARD[7]]


def board_entry(glyph, name):
    return {"glyph": glyph, "name": name}


def pick_glyph(q, board, used):
    want = (q.get("glyph") or "").strip().lower()
    for g, n in board:
        if want and n == want and g not in used:
            return g, n
    for g, n in board:
        if g not in used:
            return g, n
    raise ValueError("ran out of glyphs for this round")


def build_clue(c, slug, spotify, missing):
    if isinstance(c, str):
        return {"text": c}
    if "title" in c:
        preview = spotify.lookup(c["title"], c.get("artist", ""))
        if not preview:
            missing.append(f"{c['title']} ({c.get('artist', '')})")
        out = {"audio": {"title": c["title"], "artist": c.get("artist", ""), "preview": preview}}
    elif "image" in c:
        path = f"img/family_connect/{slug}/{c['image']}"
        if not (ROOT / path).exists():
            raise FileNotFoundError(path)
        out = {"image": path}
    else:
        out = {"text": c["text"]}
        if c.get("solution"):
            out["solutionText"] = c["solution"]
    if c.get("eg"):
        out["eg"] = True
    return out


def main(name):
    src = json.loads((SRC_DIR / f"{name}.json").read_text(encoding="utf-8"))
    title = src["title"]
    slug = imp.slugify(title)
    spotify = imp.SpotifyClient(enabled=True)
    missing = []

    rounds = []
    for r in src["rounds"]:
        board = WALL_BOARD if r["type"] == "wall" else BOARD
        used, questions = set(), []
        for q in r["questions"]:
            g, n = pick_glyph(q, board, used)
            used.add(g)
            item = {"glyph": g, "name": n.capitalize()}
            if r["type"] == "wall":
                item["groups"] = q["groups"]
                if q.get("topRow"):
                    items = {i for g in q["groups"] for i in g["items"]}
                    bad = [t for t in q["topRow"] if t not in items]
                    if bad:
                        raise ValueError(f"topRow items not on the wall: {bad}")
                    item["topRow"] = q["topRow"]
            else:
                item["clues"] = [build_clue(c, slug, spotify, missing) for c in q["clues"]]
                item["answer"] = q["answer"]
                if q.get("music"):
                    item["isMusic"] = True
            questions.append(item)
        rounds.append({
            "type": r["type"],
            "label": r.get("label") or {"connections": "Connections", "sequences": "Sequences", "wall": "The Wall"}[r["type"]],
            "board": [board_entry(g, n) for g, n in board[:len(questions)]] if r["type"] == "wall" else [board_entry(g, n) for g, n in board],
            "questions": questions,
        })

    deck = {"title": title, "slug": slug, "source": "text", "rounds": rounds}
    names = imp.assign_deck_names([deck])
    deck.update(names[slug])
    (imp.JSON_DIR / f"{slug}.json").write_text(json.dumps(deck, indent=2, ensure_ascii=False), encoding="utf-8")

    index_path = imp.JSON_DIR / "index.json"
    index = json.loads(index_path.read_text(encoding="utf-8"))
    entry = {
        "slug": slug, "title": title, "name": deck["name"], "glyph": deck["glyph"], "occasion": deck["occasion"],
        "file": f"jsons/family_connect/{slug}.json",
        "rounds": [{"type": r["type"], "label": r["label"], "count": len(r["questions"])} for r in rounds],
    }
    index["decks"] = [d for d in index["decks"] if d["slug"] != slug] + [entry]
    index_path.write_text(json.dumps(index, indent=2, ensure_ascii=False), encoding="utf-8")

    if src.get("credits"):
        (imp.REVIEW_DIR / f"{slug}_credits.md").write_text(
            "# Image credits\n\n" + "\n".join(f"- {c}" for c in src["credits"]) + "\n", encoding="utf-8")

    print(f"Built {slug}: {deck['name']} {deck['glyph']} ({deck['occasion']})")
    for r in rounds:
        print(f"  {r['label']}: {len(r['questions'])} questions")
    if missing:
        print("  Missing previews:", missing)


if __name__ == "__main__":
    main(sys.argv[1])
