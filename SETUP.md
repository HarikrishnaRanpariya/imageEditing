# Setup guide — BapslaScreen

Step by step, from a fresh clone to your first rendered screen set. Tested on macOS; Linux works with the notes in
step 2. Time: about 15 minutes (plus photo download time).

## What is (and isn't) in this repository
| In git (core) | Not in git — you create/obtain it locally |
|---|---|
| `bapsla/` Python toolchain, `templates/` HTML/CSS layouts, `config/` data, `tests/` | `.venv/` (created in step 3) |
| `.github/` Copilot skills, agents, prompts, instructions, extension | `library/` — photo index + downloaded darshan photos (step 6) |
| `assets/fonts` (OFL), `assets/ornaments` (generated SVG), YuNet face model | `assets/backgrounds/*` organisation artwork, `assets/brands/` logos, `assets/portraits/` (step 5) |
| `designs/<id>/spec.json` (recipe) + `concept.md` (the thinking) | rendered PNG/GIF/MP4/PSD outputs — re-render them (step 7) |
| | `content/` scripture cache, `history/*.jsonl`, `.cache/` — rebuilt automatically |

Photos and artwork are © BAPS Swaminarayan Sanstha; they stay on your machine and are used only for satsang screens.

## 1. Prerequisites
- **Git**, **Python 3.12** (`python3.12 --version`; macOS: `brew install python@3.12`).
- **Google Chrome**, Microsoft Edge or Chromium — used headless to render the HTML layouts.
- ~2 GB free disk for the photo library and the optional background-removal model (~180 MB).
- Optional: **VS Code** with GitHub Copilot (agent mode) to use the skills/agents in `.github/`.

## 2. Clone
```bash
git clone git@github.com:HarikrishnaRanpariya/imageEditing.git BapslaScreen
cd BapslaScreen
```
Chrome path: macOS app locations are detected automatically. On Linux/Windows (or a custom install) set
```bash
export BAPSLA_CHROME="/usr/bin/google-chrome"     # or chromium / msedge path
```

## 3. Python environment
```bash
python3.12 -m venv .venv
.venv/bin/pip install -r requirements.txt
```
(`scripts/bapsla` also creates the venv automatically on first run.)

## 4. Check the toolchain
```bash
scripts/bapsla doctor                               # Chrome, OpenCV, fonts, ornaments, layouts
scripts/bapsla ornaments                            # (re)generate SVG ornaments, incl. jharokha frames
.venv/bin/python -m unittest discover -s tests     # all tests should pass
```

## 5. Organisation artwork (local only)
Layouts that use official artwork need these files (names from `config/backgrounds.json` and `config/brands.json`).
Get them from the team's shared drive / Canva and copy them in:
```
assets/backgrounds/sinhasan-stars.png       # three gold arches on stars (center/art-windows, side/art-window)
assets/backgrounds/generated-starfield-1900x1080.jpg   # side-screen sky + cloud strip used with sinhasan-stars
assets/backgrounds/generated-clouds-strip.png
assets/backgrounds/murti-mandir-gold.png
assets/backgrounds/parampara-cosmic.png
assets/backgrounds/parampara-clouds.png
assets/backgrounds/baps-charities.png
assets/brands/baps-charities/…              # logo-white.png, tagline-white.png, flame-icon-white.png
assets/portraits/<parampara-id>.jpg          # optional official Guru Parampara portraits (ids in config/themes/satsang.json)
```
Everything else works without them (darshan-trio, hero-panorama, suvarna, sandhya, quote, welcome …).

## 6. Build the photo library
```bash
scripts/bapsla library sync --days 7        # recent vicharan darshan from baps.org (polite: 1 page/s, cached)
scripts/bapsla murti sync                   # daily murti darshan (if configured for your mandir)
scripts/bapsla library stats
```
Daily refresh (cron, macOS): `crontab -e` → `30 7 * * * /path/to/BapslaScreen/scripts/daily-sync.sh`.

## 6b. Real mandirs (for "the mandir" in designs)
```bash
scripts/bapsla mandir list                      # registered BAPS mandirs (from baps.org Global Network)
scripts/bapsla mandir fetch                     # download their official photos (local only)
scripts/bapsla mandir add-view los-angeles front /path/to/front.png --symmetric --white-bg   # optional front view
scripts/bapsla mandir silhouette los-angeles --view front                                     # check the silhouette
```
Designs use them with a `{"mandir": "<id>"}` slot or `options.mandir` (+ `options.mandir_view`). Without the
optional view photo the main photo is used and QA warns `mandir-view`.

## 7. Your first design — thinking first
```bash
# 1) spec + concept scaffold
scripts/bapsla design new --title "Ravi Sabha" --title-gu "રવિ સભા" --date 2026-11-29
# 2) write the thinking in designs/<id>/concept.md — intent, meaning of every colour, motifs, idea, light
scripts/bapsla motifs darshan night           # creative objects + symbolism + how to generate them
scripts/bapsla motifs --colours               # colour meanings
# 3) render a fast draft, look, critique, iterate
scripts/bapsla design render 2026-11-29-ravi-sabha --draft
open designs/2026-11-29-ravi-sabha/preview.png
# 4) final render (full-size photos, layered PSD, projector/stream profiles) + QA
scripts/bapsla design render 2026-11-29-ravi-sabha
```
Or one command per event category: `scripts/make-ravi-sabha`, `make-festival`, `make-kirtan`, `make-pravachan`,
`make-murti`, `make-professional`, `make-generic` (see README). Example recipes live in `designs/sample-*/`;
re-render any of them with `scripts/bapsla design render <id> --draft` once the library is synced.

## 8. Copilot (optional)
Open the folder in VS Code with GitHub Copilot. The workspace provides:
- **Skills** (`.github/skills/`): `screen-art-direction`, `event-screen-design`, `image-finishing`,
  `event-categories`, `baps-vicharan-library`, `anirdesh-scripture`, `canva-screen-publish`.
- **Agents** (`.github/agents/`): start with `studio-coordinator` ("screens for this Sunday").
- **Prompts** (`.github/prompts/`) and the `bapsla-screen` extension tools.

## 9. AI environment assets (optional)
Generated skies, clouds, textures and pichwai pattern grounds (never likenesses) use OpenAI GPT Image:
```bash
export OPENAI_API_KEY=sk-...            # in your shell profile only — never commit it
scripts/bapsla env generate indigo-dusk --kind sky --prompt "deep indigo dusk sky with faint warm horizon glow"
open assets/environment/indigo-dusk.png  # look at it
scripts/bapsla env approve indigo-dusk --by "<your name>"
```
Generated files stay local (git-ignored). See `.github/skills/image-finishing/SKILL.md` for the guardrails.

## 10. Canva (optional)
`.vscode/mcp.json` registers the official Canva connector (`https://mcp.canva.com/mcp`). VS Code: *MCP: List
Servers → canva → Start* and approve the sign-in. If sign-in fails, log in at canva.com in a browser and upload the
rendered PNGs manually (see `.github/skills/canva-screen-publish/SKILL.md`).

## Troubleshooting
| Symptom | Fix |
|---|---|
| `doctor` says Chrome missing | install Chrome or set `BAPSLA_CHROME` |
| QA `image-missing` | run `library sync`, or pin a `media_id` that exists (`scripts/bapsla --json library search …`) |
| QA `concept` warn | finish `designs/<id>/concept.md` (no `TODO` left) |
| Layout using artwork renders blank | copy the artwork from step 5 |
| Cutouts slow the first time | rembg downloads the ISNet model once into `assets/models/` |
