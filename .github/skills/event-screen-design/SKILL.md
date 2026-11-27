---
name: event-screen-design
description: Art-direct and produce BAPS sabha/utsav screen sets — center stage backdrop (2560×768) and left/right side screens (1900×1080), or any venue defined in config/venues.json. Use when the user asks to create, redesign, theme, or review event backdrops, side-screen images, festival screens, quote screens, welcome/schedule screens, or parampara backdrops.
---

# Event Screen Design

Produce a **coherent screen set** (a triptych, not three unrelated images) that puts Bhagwan Swaminarayan and
Mahant Swami Maharaj at the center of attention, reads clearly from the back of the hall, and feels reverent and
festive.

## Workflow
1. **Brief** — gather: event title (English + Gujarati), date, sabha type/utsav, venue, any specific photos or
   scripture, schedule items. If the festival maps to a palette in `config/themes/satsang.json`, use it.
2. **Freshness** — `scripts/bapsla library sync --days 7` (new darshan daily) and check
   `scripts/bapsla history show --stream designs --limit 5` to avoid repeating last week's look/photos.
3. **Plan the triptych** — choose one layout per screen (`scripts/bapsla design layouts`). Defaults:
   left `side/darshan` · center `center/darshan-trio` · right `side/quote`. See `references/layout-catalog.md`.
4. **Spec** — `scripts/bapsla design new --title … --title-gu … --subtitle … --date YYYY-MM-DD [--palette …]
   [--festival …] [--center center/hero-panorama] [--quote vato:3.12] [--schedule "7:00 PM|Dhun"]`.
   Then edit `designs/<id>/spec.json` to pin photos (`media_id`), focal points or text.
   **Think first:** complete `designs/<id>/concept.md` (intent, meaning of every colour, motifs from
   `scripts/bapsla motifs`, the creative idea, light, references, rejected ideas) before iterating — see the
   `screen-art-direction` skill. QA warns while it still has TODOs.
5. **Draft render** — `scripts/bapsla design render <id> --draft` (web-size photos, fast). View
   `designs/<id>/preview.png` and each PNG with the view tool. Critique against the checklist below; iterate.
6. **Final render** — `scripts/bapsla design render <id>` (downloads full-size photos for used slots only).
   QA must be `pass` or have only understood `warn`s. Never ship a `fail`.
7. **Record** — renders are logged automatically. Log user feedback / approvals:
   `scripts/bapsla history log feedback approved --data '{"design_id":"<id>","by":"…"}'`.
8. **Publish (optional)** — hand off to the `canva-screen-publish` skill.

## Art-direction checklist (critique every draft)
- **One focal point per screen**; the eye lands on Thakorji/Swamishri first, title second, details last.
- **Triptych balance**: side screens mirror each other in weight and brightness; center carries the title.
  Palette, ornament family and type styles are shared across all screens.
- **Faces**: never cropped at the eyes/chin, never under text, never touching the frame edge; leave head-room.
- **Readability**: title ≥ 80px on center, body ≥ format `min_text_px`; ≤ 2 typefaces per screen + Gujarati;
  ≤ ~25 words on a side screen, ≤ ~12 on the center.
- **Contrast**: light text on deep backgrounds (WCAG ≥ 4.5:1; gold-on-maroon passes, gold-on-saffron often doesn't).
- **LED-friendly**: avoid large pure-white fields (glare) and hairlines < 3px (shimmer); rich mid-dark backgrounds.
- **Respect**: authentic photos only, no flipping, no filters that change skin/vastra colours, murti never smaller
  than people photos in the same composition, parampara order intact.

## Knowledge
- `references/design-principles.md` — composition, hierarchy, colour, typography, distance-viewing maths, LED and
  projection practice, Indian temple ornament vocabulary.
- `references/layout-catalog.md` — every layout, its slots, when to use it, and how to add a new one.
- `references/pro-craft-checklist.md` — how to review a render like an art director and the seamless-compositing
  techniques the plates use (spot-lit sanctum, sliver-proof scaling, matched grain, LED black floor), with sources.
- Palettes + festivals + parampara names: `config/themes/satsang.json`.

## Adding a screen or venue
Add a format to `config/screens.json` and positions to `config/venues.json` (e.g. an "entrance" 1080×1920 portrait
screen). Then create layouts of that `kind` (add `"kind"` value to the format and layouts). No code changes needed
unless a new kind needs new auto-defaults in `bapsla/render.py:DEFAULT_LAYOUTS`.
