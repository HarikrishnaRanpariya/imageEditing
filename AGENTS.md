# AGENTS.md — BapslaScreen

Entry point for any AI agent (Copilot, Claude, Codex…). **Devotional, design and workflow rules live in
[.github/copilot-instructions.md](.github/copilot-instructions.md) — read it first; it is non-negotiable.**
This file adds commands, boundaries and where to find deeper context.

## What / why
Python toolchain (`bapsla/`, CLI `scripts/bapsla`) that renders BAPS sabha backdrops: left/right side screens
1900×1080 + center 2560×768 (`config/venues.json`) from authentic baps.org photos and anirdesh.com scripture.
A design = `designs/<id>/concept.md` (thinking) + `spec.json` (recipe) → render → QA → history.

## Commands (verified against `scripts/bapsla --help`)
```bash
.venv/bin/python -m unittest discover -s tests        # all tests, offline, ~1 s — run after any code change
scripts/bapsla doctor                                  # toolchain check (Chrome, OpenCV, fonts, layouts)
scripts/bapsla --offline design render <id> --draft    # fast render from spec.json, no network
scripts/bapsla design qa <id>                          # automated QA (add --json before the subcommand to parse)
scripts/bapsla plan "<request>"                        # coordinator plan; `run` executes it
scripts/bapsla history show --stream designs           # recorded history (append-only)
scripts/make-<category> --offline                      # ravi-sabha|sabha|kirtan|pravachan|festival|murti|generic|professional
```
Setup: [SETUP.md](SETUP.md). Python 3.12 venv in `.venv`; deps in `requirements.txt` (don't add deps without asking).

## Boundaries
- ✅ Always: use the CLI (or `bapsla_*` extension tools), keep sizes/layouts as data in `config/` + `templates/`,
  run tests, log human decisions with `scripts/bapsla history log …`.
- ⚠️ Ask first: new dependencies, network-heavy syncs (`library sync --days >7`), Canva publishing, deleting designs,
  any git operation that rewrites history.
- 🚫 Never: hand-edit render outputs (`designs/<id>/*.png|gif|mp4`, `build/`, `layered/`, `profiles/`,
  `render.json`), cached scripture `content/`, `library/`, or `history/*.jsonl`; AI-generate/alter likenesses;
  read `.env`/keys; commit photos or BAPS artwork (see `.gitignore`).
  These are enforced by hooks: `.github/hooks/bapsla-guard.json` and `bapsla-history.json`.

## Repo map
`bapsla/` toolchain · `config/` screens, venues, themes, tags, festivals, motifs · `templates/` HTML/CSS layouts +
`layouts.json` · `assets/` fonts, ornaments, models · `designs/` concept + spec (renders local) · `tests/` unittest +
`fixtures/` · `scripts/` CLI wrappers + `hooks/` · `.github/extensions/bapsla-screen/` Copilot tools + SDK hooks.

## Agent toolkit (load on demand)
| Need | Use |
|---|---|
| Any screen request | agent `studio-coordinator` (delegates to producer, art director, librarian, scripture, QA, Canva) |
| Change Python toolchain / templates | skill [toolchain-change](.github/skills/toolchain-change/SKILL.md) + `.github/instructions/toolchain.instructions.md` |
| Fresh-context review of a code diff | agent [code-reviewer](.github/agents/code-reviewer.agent.md) |
| Read-only "where is X / how does Y work" | agent [repo-explorer](.github/agents/repo-explorer.agent.md) |
| Review a rendered design | agent `screen-qa-reviewer` / prompt `/review-screens` |
| Multi-session task | copy [.github/agent-templates/long-task.md](.github/agent-templates/long-task.md) |

Other skills: `.github/skills/` (event-screen-design, screen-art-direction, image-finishing, event-categories,
baps-vicharan-library, anirdesh-scripture, canva-screen-publish). Improvement log: [AI-AGENT-IMPROVEMENTS.md](AI-AGENT-IMPROVEMENTS.md).

## Definition of done
Tests pass (show the `Ran N tests … OK` line) · affected design re-rendered and `design qa` has no `fail` ·
`git status` shows only intended files · history entry written for user-visible decisions.
