# BapslaScreen

Creative **event backdrop and side-screen images for BAPS sabhas**, built from authentic darshan photos on
[baps.org/vicharan](https://www.baps.org/vicharan.aspx) and scripture from [anirdesh.com](https://www.anirdesh.com).

Main sabha hall (configurable in `config/venues.json`):

| Position | Format | Default layout |
|---|---|---|
| left | 1900×1080 | `side/darshan` — today's darshan of Swamishri |
| center | 2560×768 | `center/darshan-trio` — Thakorji · title · Swamishri |
| right | 1900×1080 | `side/quote` — Swamini Vat / Vachanamrut |

## Quick start
**New here? Follow [SETUP.md](SETUP.md)** — step-by-step install, local artwork, photo library and first render.

Every design starts with its thinking: `designs/<id>/concept.md` (intent, meaning of every colour, motifs and the
creative idea — `scripts/bapsla motifs`, `scripts/bapsla design concept <id>`), then the spec, then renders.
```bash
scripts/bapsla doctor                                  # Chrome, OpenCV, fonts, layouts
scripts/bapsla library sync --days 7                   # pull recent vicharan galleries
scripts/bapsla design auto --title "Ravi Sabha" --title-gu "રવિ સભા" \
    --subtitle "Guru Bhakti" --date 2026-11-29 --draft # spec + fast draft render
open designs/2026-11-29-ravi-sabha/preview.png         # hall preview of all screens
scripts/bapsla design render 2026-11-29-ravi-sabha     # final render + QA + history
```
Edit `designs/<id>/spec.json` to pin photos (`media_id`), crops (`focal`), layouts, text or the quote, then re-render.
Other layouts: `center/hero-panorama`, `center/parampara`, `side/darshan-portrait`, `side/welcome` (with schedule).
Palettes: kesari-gold, royal-maroon, night-indigo, ivory-lotus, festive-emerald (festivals map to them).

## Talk to it (coordinator)
```bash
scripts/bapsla plan "ravi sabha this sunday plus diwali backdrop and a charities talk on \"Blood Drive\""
scripts/bapsla run  "ravi sabha this sunday plus diwali backdrop and a charities talk on \"Blood Drive\""
scripts/bapsla deliver <design-id>     # zip: screens, slides, layered PSD, projector/stream profiles, motion, manifest
```
In Copilot, just ask the **studio-coordinator** agent (or `/studio`); a prompt hook drafts the plan automatically.

## Finishing (Photoshop-style, darshan photos always protected)
`--look temple-glow | cinematic | festive-sparkle | soft-matte | moonlight | brand-clean | none` — masked
adjustment-layer stacks (`config/looks.json`). `--center center/cutout-duo --side side/cutout` = background-removed
Thakorji/Swamishri (team's Canva style) with a quality gate. Photos are prepared at their exact displayed size
(Lanczos, lossless, sRGB-managed) and QA fails if finishing changes a single protected darshan pixel.
Final renders also write `layered/*.psd` (Photoshop / Photopea / Affinity / GIMP) and `profiles/{projector,stream}/`.
Optional AI **environment** assets (skies, textures, pattern grounds — never likenesses):
`scripts/bapsla env generate <id> --kind sky --prompt "…"` → review → `scripts/bapsla env approve <id>` (needs
`OPENAI_API_KEY`).

## One command per event category (online or `--offline`)
```bash
scripts/make-ravi-sabha --cuesheet http://10.102.20.197:4001/cuesheet/   # whole pack from the Ontime cue sheet
scripts/make-ravi-sabha --segment "katha:Hindu Dharma" --segment "lecture:Healing in Harmony"
scripts/make-sabha --title "Satsang Shibir" --title-gu "સત્સંગ શિબિર" --photo-query shibir
scripts/make-kirtan [--kirtan 1.1 --lyrics] [--animate]
scripts/make-pravachan --topic "Hindu Dharma" --topic-gu "હિન્દુ ધર્મ"
scripts/make-festival --festival diwali          # hari-jayanti, vasant-panchami, guru-purnima, janmashtami,
                                                 # msm-janmotsav, psm-janmotsav, sharad-purnima, annakut, …
scripts/make-murti                               # today's LA murti darshan in the Sinhasan_Stars arches
scripts/make-generic --background parampara-cosmic
scripts/make-professional --title "…" --subtitle "…"   # BAPS Charities brand + slide backgrounds
```
Each set = centre + one side design shown on **both** side screens (right mirrored). Text is minimal by default
(`--detail` for captions). `--animate` adds a looping centre MP4 + GIF. `--draft` = fast preview.
Festival dates/tithi: `scripts/bapsla festival dates`. Scripture: `content vato|vachanamrut|diksha|kirtan|sites`.
Daily refresh (vicharan + murti darshan): `scripts/daily-sync.sh`.

## Copilot customisations
| Kind | Location |
|---|---|
| Repo instructions | `.github/copilot-instructions.md` (devotional rules, workflow) |
| Path instructions | `.github/instructions/*.instructions.md` (layouts, toolchain, satsang terminology) |
| Skills | `.github/skills/{screen-art-direction, image-finishing, event-categories, event-screen-design, baps-vicharan-library, anirdesh-scripture, canva-screen-publish}` |
| Agents | `.github/agents/{studio-coordinator (start here), event-producer, screen-art-director, vicharan-librarian, scripture-researcher, screen-qa-reviewer, canva-publisher}` |
| Prompts | `.github/prompts/{studio, premium-finish, ravi-sabha, sabha-screens, festival-screens, pravachan, professional, murti-darshan, daily-sync, review-screens}.prompt.md` |
| Tools + SDK hooks | `.github/extensions/bapsla-screen/extension.mjs` → `bapsla_*` tools (incl. `bapsla_make`, `bapsla_ravi_sabha`, `bapsla_festival`, `bapsla_murti_sync`, `bapsla_plan`, `bapsla_finish`), hooks: session context, prompt → draft plan, post-render art-direction gate, history guard, Canva logging |
| Agent entry point | `AGENTS.md` (commands, boundaries, toolkit) · `CLAUDE.md` → pointer · `.github/agents/{code-reviewer, repo-explorer}` · skill `toolchain-change` |
| Hooks (CLI/agent) | `.github/hooks/bapsla-history.json` → `scripts/hooks/history_hook.py`; `.github/hooks/bapsla-guard.json` → `scripts/hooks/agent_guard.py` (blocks secrets, destructive commands, edits to renders/`content/`/`library/`) |
| MCP | Canva: `.vscode/mcp.json` and `~/.copilot/mcp-config.json` (`https://mcp.canva.com/mcp`, OAuth login on first use) |

## Recorded history
Append-only JSON Lines in `history/`: `designs` (spec/render/QA with every photo + source page + quote), `library`
(syncs), `content` (scripture fetches), `canva` (publishes/tool calls), `sessions` (prompts/tool activity via hooks),
`feedback` (reviews, approvals, rationale). `scripts/bapsla history show --stream designs`. Photo reuse within 30
days is penalised in ranking and flagged by QA.

## Research library
Save selected public links locally; no post text or images are downloaded. The SQLite database
`library/research.db` is git-ignored; additions are recorded in the feedback history.
```bash
scripts/bapsla research add "https://example.org/design" --title "Design reference" --tag typography --notes "Layout ideas"
scripts/bapsla research search typography
scripts/bapsla --json research search
```
Anonymous Reddit research uses the third-party Arctic Shift archive and may be incomplete or delayed.

## Layout of the repo
`bapsla/` Python toolchain (render · layout_ctx registry · chrome · finishing · cutout · deliver · motion ·
coordinator · program · categories · library · content) · `config/` screens, venues, theme, tags, sources, categories, festivals, programs,
backgrounds, brands · `reference/cuesheet/` local Ontime cue-sheet snapshots (not in git; sanitised sample in `tests/fixtures/ontime-rundown.json`) · `templates/` HTML/CSS layouts ·
`assets/` fonts (OFL), generated SVG ornaments, YuNet face model (opencv_zoo), `backgrounds/` org artwork
(Sinhasan_Stars, Guru Parampara, mandir, BAPS Charities), `brands/` logos, optional `portraits/` ·
`library/` index.db + images (local only) · `content/` cached scripture (local) · `designs/` concept.md + spec.json (renders stay local) · `config/motifs.json` creative objects, colour meanings and ideas · `tests/`.

## Notes
- Recent vicharan "FullSizeImages" are often only 1200px wide, so full-bleed side screens upscale ~1.6× (QA warns).
  Prefer arch layouts for those, or older galleries with true originals.
- For Guru Parampara backdrops add official portraits as `assets/portraits/<id>.jpg`
  (ids in `config/themes/satsang.json`).
- Photos © BAPS Swaminarayan Sanstha — for satsang use only; downloaded files stay local.
- Tests: `.venv/bin/python -m unittest discover -s tests`
