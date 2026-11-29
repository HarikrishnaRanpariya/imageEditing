# BapslaScreen — Copilot instructions

> Commands, boundaries, repo map and the agent toolkit (reviewer, explorer, toolchain-change skill): [AGENTS.md](../AGENTS.md).

This repository produces **event backdrop and side-screen images for BAPS satsang sabhas** (main sabha hall:
left side screen 1900×1080, center stage screen 2560×768, right side screen 1900×1080 — see `config/venues.json`).

## Always
- Use the project toolchain, not ad-hoc scripts: `scripts/bapsla …` (or the `bapsla_*` tools from the
  `.github/extensions/bapsla-screen` extension). Add `--json` when you need to parse output.
- Screen sizes, venues and layouts are **data** (`config/screens.json`, `config/venues.json`,
  `templates/layouts.json`). Never hard-code a resolution in code or prompts; add a format/venue instead.
- Every design is a `designs/<id>/spec.json` → `scripts/bapsla design render <id>` → QA. Do not hand-edit PNGs.
- **Thought before design**: write `designs/<id>/concept.md` (scaffolded by `design new` / `design concept <id>`) —
  intent, the meaning behind every colour and object (`scripts/bapsla motifs`), the creative idea, light and
  composition, references consulted, rejected ideas — then build the spec and render.
- Everything meaningful is recorded in `history/*.jsonl` automatically by the CLI. When you make a decision the CLI
  can't see (user feedback, Canva publish, manual photo choice), log it:
  `scripts/bapsla history log feedback note --data '{"design_id":"…","note":"…"}'`.
- Check `scripts/bapsla history show --stream designs` before picking photos so the same darshan isn't repeated week
  after week (the ranking already penalises reuse within 30 days).

## Start here
- The **studio-coordinator** agent is the default entry point: it plans (`bapsla plan "<request>"`), delegates to the
  specialists, reviews every preview and packages the result. Specialists: event-producer, screen-art-director,
  vicharan-librarian, scripture-researcher, screen-qa-reviewer, canva-publisher.
- Finishing (looks, cutouts, PSD, output profiles, motion): `.github/skills/image-finishing/`.

## Screen sets
- Categories have one command each: `scripts/make-{ravi-sabha,sabha,kirtan,pravachan,festival,murti,generic,professional}`
  (`--offline` works everywhere; `--animate` adds a looping centre MP4/GIF). See `.github/skills/event-categories/`.
- Left and right screens always show the **same** image, layout mirrored (never the photo). Centre and sides share
  one theme/palette.
- Keep text minimal and reusable: titles only — no speaker names, times, "Jay Swaminarayan" filler or cue-sheet
  details unless the user asks (`--detail`).
- "Ravi Sabha" without a date = today if Saturday/Sunday, otherwise the coming Sunday.

## Devotional guidelines (non-negotiable)
- **Bhagwan Swaminarayan** (murti/Thakorji) and **Pragat Brahmaswarup Mahant Swami Maharaj** are the primary focus;
  the center screen must feature at least one of them (QA fails otherwise).
- Use **authentic photographs only** (baps.org vicharan galleries or official portraits in `assets/portraits/`;
  real mandirs from `config/mandirs.json` — BAPS Global Network). **"Modern" changes the design language only, never
  the mandir, murti, guru, sampradaya facts or scripture** — see `.github/instructions/satsang-content.instructions.md`.
  Never AI-generate, morph, cartoonise, face-swap or "enhance" likenesses of Bhagwan or the Gurus.
- Never mirror/flip, distort the aspect ratio, crop through a face, or place text over a face or murti.
- Guru Parampara order is fixed: Bhagwan Swaminarayan → Aksharbrahma Gunatitanand Swami → Bhagatji Maharaj →
  Shastriji Maharaj → Yogiji Maharaj → Pramukh Swami Maharaj → Mahant Swami Maharaj. Use honorifics
  (`config/themes/satsang.json`).
- On vicharan captions "Swamishri" means the guru of that era: Pramukh Swami Maharaj before 13 Aug 2016,
  Mahant Swami Maharaj after. The tagger handles this — don't override it by hand.
- Scripture quotes come from anirdesh.com via `scripts/bapsla content …` with the exact reference shown on screen.
  Never paraphrase scripture as a quote, and never trim the Gujarati and English independently.

## Design craft
Follow `.github/skills/event-screen-design/` (composition, typography for distance viewing, LED-safe color, triptych
continuity). Text must stay above each format's `min_text_px` and inside the safe margin.
For anything that must look professional/artist-level, also use `.github/skills/screen-art-direction/` (concept and
token plan first, scored critique, refine rather than add) and the seamless-compositing checklist in
`event-screen-design/references/pro-craft-checklist.md`.

## Python
Python 3.12 venv in `.venv` (`requirements.txt`: Pillow, opencv-python-headless<5). Standard library for HTTP.
Run tests with `.venv/bin/python -m unittest discover -s tests`.
