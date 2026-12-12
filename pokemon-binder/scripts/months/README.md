# Months mode and Chinese exclusives: build pipeline

Everything here regenerates `pokemon-binder/months-data.js` and `pokemon-binder/cn-data.js`. Run from this folder with `python3` (needs Pillow).

## Months mode (`build_months.py`)

- `master.json`: every artwork (`idx`, TCGplayer art id) and its prints (language, product id, set, price, date).
- `audit.json`, `recall.json`: the original month and hanafuda review passes.
- `decisions.json`: the by-eye edits on top of those passes. **Edit this file, then run `python3 build_months.py`.**
  - `add_m`: `"idx": [month, "reason"]`, or a list of those for several months. A card that already has a month keeps it and gains the new one.
  - `move_m`: `"idx": month` changes a card's main month. Its old month stays as a second month unless the idx is also in `move_only`.
  - `no_second`: `[idx, month]` pairs that remove a second month.
  - `reject_m`: idx list that takes cards out of Months mode entirely.
  - `cue`: `"idx": "text"` rewrites a card's description.
  - `theme`: `"idx": {"month": "Theme label"}` pins a card to one of that month's themes, overriding the keyword match in `month-themes.js`.
  - `add_h` / `reject_h`: hanafuda tags (`[idx, month, role, motif, note, confidence]` / `"idx:month"`).
  - `merge`: `[keep, drop]` pairs that fold an English print into its Japanese twin.

## Chinese exclusives (`build_cn.py`)

- `cn_cards.json`: the Simplified Chinese exclusive cards (PriceCharting id, set, price, release date, image URL).
- Placements (season, month, hanafuda, dex number) live in the `PLACE` table at the top of `build_cn.py`.
- Images are cached in `pokemon-binder/art/cn/`. A missing image is downloaded from PriceCharting on the next run.
- Prices are a snapshot; update `p` in `cn_cards.json` to refresh them.

## Month themes

The themed subsections in each month's mood gallery are not built here. They're defined in `pokemon-binder/month-themes.js` as keyword patterns matched against each card's description at page load.
