"""
Build the People, Places, Things daily schedule.

Reads every list in lists/ppt/{people,places,things}/*.json and writes jsons/ppt_schedule.json:
  {"start": "2026-12-01", "lists": {"people": [...files], ...},
   "days": [{"people": [[file, subset_index], [file, subset_index]], "places": [...], "things": [...]}, ...]}

Rules:
  * 2 lists per column per day.
  * A list can't come back within COOLDOWN days.
  * The two lists in a column on the same day never share a theme tag (no two Oscar lists, two
    sports-team lists, two country lists...).
  * Each list rotates through its subsets: the hidden subset is picked from the ones it has used least,
    so a list doesn't hand out the same secret subset twice before cycling through the rest.
The schedule is fixed ahead of time, so adding lists later only changes days from the regeneration on
(regenerate with a later START to leave earlier days frozen).

Usage (from the repo root): python3 scripts/ppt/buildSchedule.py
"""
import glob
import json
import os
import random
from collections import Counter, defaultdict

START = "2026-12-01"
DAYS = 730
COOLDOWN = 15
COLUMNS = ["people", "places", "things"]

# Theme tags by filename keyword: two lists sharing a tag never appear in one column on one day
TAGS = {
    "oscar": "oscar", "emmy": "emmy", "grammy": "music", "idol": "music", "band": "music", "beatles": "music",
    "halftime": "music", "swift": "music",
    "mlb": "baseball", "3000": "baseball", "500_home": "baseball",
    "nba": "basketball", "nfl": "football", "super_bowl": "football", "nhl": "hockey",
    "wimbledon": "tennis", "masters": "golf", "premier": "soccer", "mls": "soccer", "world_cup": "soccer",
    "acc_": "college", "sec_": "college", "big_ten": "college",
    "countries": "countries", "borders": "countries", "speakers": "countries", "members": "countries",
    "nations": "countries", "soviet": "countries", "equator": "countries", "populous_countries": "countries",
    "capitals": "capitals",
    "us_": "us_geo", "states": "us_geo", "cities": "us_geo",
    "olympic": "olympics",
    "pixar": "animation", "disney": "animation", "ghibli": "animation", "animated": "animation",
    "bond": "film_series", "star_wars": "film_series", "mcu": "film_series", "nolan": "film_series",
    "hitchcock": "film_series", "grossing": "film_series", "best_pictures": "film_series",
    "pokemon": "pokemon", "monopoly": "board_games", "clue": "board_games", "operation": "board_games",
    "risk": "board_games",
    "presidents": "politics", "pms": "politics", "justices": "politics", "cabinet": "politics",
}


def tags_of(fname):
    return {tag for kw, tag in TAGS.items() if kw in fname}


def main():
    random.seed(1201)
    root = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
    lists, n_subs = {}, {}
    for col in COLUMNS:
        files = sorted(os.path.basename(f) for f in glob.glob(os.path.join(root, "lists", "ppt", col, "*.json")))
        lists[col] = files
        for f in files:
            d = json.load(open(os.path.join(root, "lists", "ppt", col, f)))
            n_subs[(col, f)] = len(d.get("auto_subsets", [])) + len(d.get("manual_subsets", []))
    last = {}                       # (col, file) -> last day used
    sub_uses = defaultdict(Counter)  # (col, file) -> subset index -> uses
    days = []
    for day in range(DAYS):
        entry = {}
        for col in COLUMNS:
            chosen = []
            # Most overdue lists first, ties broken randomly
            pool = sorted(lists[col], key=lambda f: (last.get((col, f), -10**6), random.random()))
            for f in pool:
                if len(chosen) == 2:
                    break
                if day - last.get((col, f), -10**6) < COOLDOWN:
                    continue
                if chosen and tags_of(f) & tags_of(chosen[0]):
                    continue
                chosen.append(f)
            if len(chosen) < 2:     # fallback: ignore the theme rule rather than stall
                chosen += [f for f in pool if f not in chosen][:2 - len(chosen)]
            pair = []
            for f in chosen:
                key = (col, f)
                last[key] = day
                uses = sub_uses[key]
                fewest = min(uses[i] for i in range(n_subs[key]))
                sub = random.choice([i for i in range(n_subs[key]) if uses[i] == fewest])
                uses[sub] += 1
                pair.append([f, sub])
            entry[col] = pair
        days.append(entry)
    out = {"start": START, "lists": lists, "days": days}
    path = os.path.join(root, "jsons", "ppt_schedule.json")
    with open(path, "w") as fh:
        json.dump(out, fh, separators=(",", ":"))
    gaps = []
    for col in COLUMNS:
        seen = {}
        for i, d in enumerate(days):
            for f, _ in d[col]:
                if f in seen:
                    gaps.append(i - seen[f])
                seen[f] = i
    print(f"Wrote {path}: {DAYS} days from {START}, {sum(len(v) for v in lists.values())} lists, "
          f"min gap {min(gaps)} days, avg gap {sum(gaps) / len(gaps):.1f}")


if __name__ == "__main__":
    main()
