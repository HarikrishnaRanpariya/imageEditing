---
name: event-categories
description: Produce screen sets by design category — Ravi Sabha pack (from the Ontime cue sheet), kirtan, pravachan/katha (live telecast), festival/utsav, murti darshan (Sinhasan_Stars arches), BAPS generic artwork, and professional events (BAPS Charities etc.), online or offline, including animated centre screens. Use for "make this Sunday's ravi sabha screens", "diwali backdrop", "pravachan on X", "charities presentation", "murti darshan background", or "animated backdrop".
---

# Event categories

One command per category (`scripts/make-<category>` = `scripts/bapsla make <category>`; Copilot tool `bapsla_make`,
`bapsla_ravi_sabha`). Every set = **one centre design + one side design**; the side design appears on BOTH side
screens and the right one is the mirrored layout (photos/text never flipped) so each half of the hall sees the same
image facing the centre. Text is **minimal** (titles only) so images are reusable; `--detail` adds captions/dates.

| Command | Centre | Sides | Notes |
|---|---|---|---|
| `make-ravi-sabha [--cuesheet URL\|file] [--segment kind:topic]` | — | — | Whole pack in running order. Date = today if Sat/Sun, else next Sunday. |
| `make-sabha --title … [--photo-query shibir]` | darshan-trio / topic hero | welcome card | `--photo-query` pulls a topic photo of Swamishri from past vicharan. |
| `make-kirtan [--kirtan 1.1 --lyrics]` | stage: Thakorji · Kirtan Aradhana · Swamishri dissolving into a dark floor | Thakorji stage card | Lyrics slides only on request (AV team usually overlays its own). |
| `make-pravachan --topic … [--topic-gu …]` | stage: Swamishri bust · **dark speaker bay** · topic title (Gujarati from glossary) | Thakorji stage card | Speaker sits in front of the centre with live telecast. |
| `make-festival --festival <id> [--year Y]` | per-festival format (mosaic, medallion, hero, parampara art) | utsav card | Photos from past BAPS celebrations on that exact date; name + tithi from the anirdesh utsav calendar. |
| `make-murti` | today's LA khand murti in the Sinhasan_Stars arches | one arch (Akshar-Purushottam Maharaj) | `scripts/bapsla murti sync` first (daily job does it). |
| `make-generic --background <id>` | org artwork full-bleed | same art cropped to figures | Text only in declared safe zones. |
| `make-professional --title … [--brand baps-charities]` | brand field + logo + title | brand card | Also renders `extras/` slide backgrounds (title + content) for presenters' decks. |

Common flags: `--date`, `--palette`, `--draft` (fast), `--animate` (centre MP4 + GIF loop), `--sync` (refresh first),
`--offline` (no network: local library + cached content only), `--center/--side` layout overrides, `--image <media_id|file>`.

## Workflow
1. Online prep (weekly / daily job): `scripts/daily-sync.sh` (vicharan + murti darshan). For a festival in a new
   year: `scripts/bapsla festival research <id> --years 2025 2026`.
2. Generate: run the category command (or `make-ravi-sabha --cuesheet http://<ontime>:4001/cuesheet/`).
3. Review `designs/<id>/preview.png` (pack: `designs/<date>-ravi-sabha/pack-preview.png`) with the view tool; fix QA
   `fail`s; iterate with layout/palette/photo overrides.
4. Final render without `--draft`; log approval: `scripts/bapsla history log feedback approved --data '{…}'`.

## Design rules learned from the team
- No cue-sheet details on screens (no speaker names, times, "Jay Swaminarayan" filler) unless asked.
- Side and centre share one palette/theme; QA warns on hue clash (`set-harmony`).
- Festival look comes from **real BAPS festival photographs** (vicharan galleries of that utsav), not clip-art.
- Pravachan: dark area only behind the seated speaker (mid-centre bottom); image + title stay visible.
- Professional events use the brand system in `config/brands.json` (BAPS Charities red, white logo, Open Sans).

## Extending
- New festival: add to `config/festivals.json` (calendar_names must match the anirdesh utsav calendar; pick a
  `layouts.center` and slot queries `{"festival": "<id>"}`), then `festival research`.
- New brand: add assets under `assets/brands/<id>/` + entry in `config/brands.json`.
- New program (e.g. youth convention): copy `ravi-sabha` in `config/programs.json`; run `bapsla make program <id>`.
- New artwork: `scripts/bapsla backgrounds add <file> --id <id>`, then set its text `zones` (or `windows` for
  framed art) after checking the figures' positions.
