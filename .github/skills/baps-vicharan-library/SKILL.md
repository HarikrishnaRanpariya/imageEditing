---
name: baps-vicharan-library
description: Build, update, search and curate the local photo library from BAPS daily vicharan galleries (https://www.baps.org/vicharan.aspx) — Mahant Swami Maharaj (2016+) and Pramukh Swami Maharaj archive (1999–2016). Use when the user asks to sync/refresh images, find darshan photos of Swamishri or Thakorji, look up past vicharan history, or pick photos for a screen.
---

# BAPS Vicharan Library

The library is a SQLite index (`library/index.db`) of every gallery photo on the BAPS vicharan pages, with captions,
date, location, auto-tags, face positions and quality scores. Web-size images (~600px) are downloaded for browsing;
full-size originals are fetched **only** for photos actually used in a render.

## How the source site is structured (learned from the pages)
- Month listing: `https://www.baps.org/vicharan.aspx?yr=YYYY&mn=M` (current guru, 2016→).
  Archive: `https://www.baps.org/HH-Pramukh-Swami-Maharaj-Vicharan.aspx?yr=YYYY&mn=M` (1999–2016).
- Day page: `https://www.baps.org/Vicharan/YYYY/DD-Month-YYYY-<pageId>.aspx` (sometimes 2 pages a day, or a range
  like `11--12-January-2012`). `<title>` = "DD Month YYYY - HH Mahant Swami Maharaj's Vicharan, <City>, <Country>".
- Gallery: `/Data/Sites/1/Media/GalleryImages/<galleryId>/WebImages/<file>` (~600px) and the same path under
  `/FullSizeImages/` (camera originals, often 4000×6000, 10–15 MB). Caption = `img alt`.
- One YouTube video id per day page in the hidden input `…hdfVideoId`.
- Captions say **"Swamishri"** for the guru of that era → era-aware tagging (Pramukh Swami before 13 Aug 2016).

## Commands
```bash
scripts/bapsla library sync --days 7                       # daily refresh (default)
scripts/bapsla library sync --since 2026-01-01 --until 2026-03-31   # backfill a range
scripts/bapsla library sync --since 2015-01-01 --until 2015-12-31 --no-download  # index only (archive research)
scripts/bapsla library stats
scripts/bapsla --json library search --subject mahant-swami --orientation landscape --since 2026-10-01
scripts/bapsla --json library search --subject bhagwan-swaminarayan --exclude mahant-swami   # Thakorji-only darshan
scripts/bapsla --json library search --text "Gondal" --scene puja
scripts/bapsla --json library search --festival diwali
scripts/bapsla library show <media_id>
scripts/bapsla library fetch <media_id>                    # full-size → render-ready copy
scripts/bapsla library retag                               # after editing config/tags.json
```

Tags: `subject:<bhagwan-swaminarayan|mahant-swami|pramukh-swami|yogiji-maharaj|shastriji-maharaj|bhagatji-maharaj|gunatitanand-swami|murti|mandir>`,
`scene:<puja|darshan|sabha|arti|kirtan|blessing|children|festival|scripture|travel|murti-pratishtha>`,
`festival:<id from theme>`, `quality:low-hero`, `caption:none`.

## Ranking (library.search)
Score = recency (decays over ~3 months) + sharpness + detected faces − crop penalty (vs. target aspect)
− reuse penalty (used in a design within 30 days, or often). Prefer the top result unless the user wants a
specific prasang.

## Curation guidance
- **Thakorji slots**: `subject:bhagwan-swaminarayan` *without* `mahant-swami` gives pure murti darshan (shangar
  photos are usually the first images of each day page).
- **Swamishri hero**: prefer clear frontal faces (faces detected), calm expression, uncluttered background;
  landscape for full-bleed side screens, portrait for arch layouts.
- Avoid: crowds with no clear subject, motion blur, backs of heads, documents/screens, low light.
- Older gurus (Shastriji, Yogiji, Bhagatji, Gunatitanand Swami) rarely appear in vicharan photos — place official
  portraits in `assets/portraits/<parampara-id>.jpg`; the parampara layout uses them automatically.
- Look at candidates before choosing: open `local_web` paths from search results (view tool) — captions alone can
  mislead.
- Record manual choices: `scripts/bapsla history log feedback photo-choice --data '{"media_id":"…","why":"…"}'`.

## Respect & usage
Photos are © BAPS Swaminarayan Sanstha. Use them for BAPS sabha/event screens only, keep the downloaded files local
(git-ignored), and keep the scraper polite (1 page/second, cached).
