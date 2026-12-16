---
trigger: always_on
description: "Game and tool UI stays minimal: no keyboard-hint bars and no unrequested meta or helper elements."
---

# Minimal Game UI

Applies to every game, page, and tool in this repo.

- **No keyboard-hint bars.** Never show "Space / Right: Next", "Esc: Board", "Select 4 tiles" or similar shortcut legends. Keyboard shortcuts can still work; just don't display them.
- **No unrequested meta or helper UI.** Don't add answer counts, difficulty dots, round or contents chips, points ladders, per-item point labels, explanatory captions ("Wager 3 for +5"), subtitles under page titles, or stats pills unless the user asks for them. When in doubt, leave it out and offer it in one line.
- **Don't reveal what's inside a game** on menus or pickers (no round or question counts per deck).
- Prefer understated navigation (plain links separated by middle dots) over pill tabs.
