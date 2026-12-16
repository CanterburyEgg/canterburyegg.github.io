---
trigger: always_on
description: "The user already runs a local server on port 8090; never start servers. Don't include screenshots in reports."
---

# Local Workflow

- The user keeps a static server running at http://127.0.0.1:8090 that serves this repo's root. Use it for headless-browser checks. **Never start another server** (no `python -m http.server`, no dev servers). If 8090 isn't responding, ask the user.
- **Don't show screenshots in replies.** The user checks pages live. Take screenshots only when needed for your own verification, don't embed or link them in replies, and delete any saved in the repo before committing.
- Pass the same instructions to subagents and workflow agents when they build or test pages.
