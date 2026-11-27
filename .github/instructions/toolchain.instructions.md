---
applyTo: "bapsla/**,tests/**,scripts/**,config/**"
description: "Rules for the bapsla Python toolchain, scrapers and configuration"
---
# Toolchain rules

- Python 3.12, `from __future__ import annotations`, standard library for HTTP (`bapsla/net.py`). Only Pillow and
  opencv-python-headless (<5, optional) as third-party deps — justify any new dependency.
- All network access goes through `bapsla.net` (cache + throttle + retries + project User-Agent). Be polite to
  baps.org and anirdesh.com: never parallelise requests, never lower `min_delay_sec` below 1s for pages.
- Vicharan day pages are immutable once published → cached 30 days; month listings for the current month → 6h.
- Full-size originals (10–15 MB) are downloaded only for photos actually used in a render
  (`library.ensure_render_image`) and reduced to a ≤3200px render copy. Don't bulk-download full-size images.
- New tagging keywords go in `config/tags.json`, then `scripts/bapsla library retag`. Keep the era-aware
  "Swamishri" logic in `bapsla/tagger.py`.
- Every state-changing command must write a `history.record(...)` entry (stream: designs | library | content |
  canva | sessions | feedback). History files are append-only — never rewrite or truncate them.
- CLI commands must support `--json` (the Copilot extension tools parse it) and return non-zero with
  `{"error": …}` on failure.
- Tests live in `tests/` (unittest, offline, fixtures in `tests/fixtures/`). Add a fixture rather than hitting the
  network in tests.
