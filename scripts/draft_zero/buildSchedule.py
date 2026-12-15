#!/usr/bin/env python3
"""Generate or append to jsons/draft_zero_schedule.json.

Preserves any existing schedule order so adding new entries to
jsons/draft_zero_pages.json never reshuffles past days.
"""

import json
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PAGES_PATH = ROOT / "jsons" / "draft_zero_pages.json"
SCHEDULE_PATH = ROOT / "jsons" / "draft_zero_schedule.json"
SEED = "draft-zero-schedule-v1"


def mix_movies_and_tv(entries, rng):
    """Shuffle movies and TV shows while keeping them evenly mixed."""
    movies = [e for e in entries if e["media_type"] == "movie"]
    shows = [e for e in entries if e["media_type"] != "movie"]
    rng.shuffle(movies)
    rng.shuffle(shows)

    if not shows or not movies:
        combined = movies + shows
        rng.shuffle(combined)
        return combined

    # Place each TV show into a random position within its evenly spaced bucket
    total = len(movies) + len(shows)
    bucket_size = total / len(shows)
    tv_slots = set()
    for i in range(len(shows)):
        lo = int(round(i * bucket_size))
        hi = max(lo, int(round((i + 1) * bucket_size)) - 1)
        slot = rng.randint(lo, min(hi, total - 1))
        while slot in tv_slots:
            slot = (slot + 1) % total
        tv_slots.add(slot)

    result = []
    mi = 0
    ti = 0
    for idx in range(total):
        if idx in tv_slots:
            result.append(shows[ti])
            ti += 1
        else:
            result.append(movies[mi])
            mi += 1
    return result


def main():
    with PAGES_PATH.open("r", encoding="utf-8") as f:
        pages = json.load(f)

    # Deduplicate pages by (tmdb_id, media_type)
    seen = set()
    unique_entries = []
    for p in pages:
        key = (int(p["tmdb_id"]), str(p["media_type"]))
        if key in seen:
            continue
        seen.add(key)
        unique_entries.append({"tmdb_id": key[0], "media_type": key[1]})

    existing = []
    existing_keys = set()
    if SCHEDULE_PATH.exists():
        with SCHEDULE_PATH.open("r", encoding="utf-8") as f:
            existing = json.load(f)
        for item in existing:
            existing_keys.add((int(item["tmdb_id"]), str(item["media_type"])))

    new_entries = [
        e for e in unique_entries if (e["tmdb_id"], e["media_type"]) not in existing_keys
    ]

    if not new_entries and existing:
        print(f"Schedule up to date ({len(existing)} entries).")
        return

    rng = random.Random(f"{SEED}:{len(existing)}")
    shuffled_new = mix_movies_and_tv(new_entries, rng)
    schedule = existing + shuffled_new

    with SCHEDULE_PATH.open("w", encoding="utf-8") as f:
        json.dump(schedule, f, indent=2)
        f.write("\n")

    tv_count = sum(1 for x in schedule if x["media_type"] == "tv")
    movie_count = len(schedule) - tv_count
    print(
        f"Wrote {len(schedule)} entries ({movie_count} movies, {tv_count} TV) "
        f"to {SCHEDULE_PATH.relative_to(ROOT)} (added {len(shuffled_new)})."
    )


if __name__ == "__main__":
    main()
