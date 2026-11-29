# AI-agent improvements: BapslaScreen (2026-11-28)

Scored against the 12-item agent-repo rubric (0–3). Only agent-structure and agent-facing docs were changed. The
owner's uncommitted work (`bapsla/*.py`, `config/`, `templates/`, `tests/test_studio.py`, `.gitignore`,
`layout-catalog.md`, new designs/ornaments) was **not touched**. Nothing was committed.

## Scorecard
| # | Rubric item | Before | After | Notes |
|---|---|---|---|---|
| 1 | Instruction file | 2 | 3 | Strong `copilot-instructions.md`, but no `AGENTS.md`/`CLAUDE.md` for other agents. Added a concise AGENTS.md (commands checked against `--help`, boundaries, map, toolkit) and a CLAUDE.md pointer. |
| 2 | Path-scoped instructions | 3 | 3 | `toolchain`, `screen-layouts`, `satsang-content` already exist. |
| 3 | Skills | 3 | 3 | 7 domain skills with references. Added `toolchain-change` for code/template changes. |
| 4 | Hooks | 2 | 2.5 | History guard + session logging existed. Added `agent_guard`, which blocks secrets, destructive commands and edits to renders, `content/` and `library/`. Still no post-edit lint hook or stop hook. |
| 5 | Subagents | 2 | 3 | 7 domain agents, including a render QA reviewer. Added a fresh-context `code-reviewer` (explain back, then hostile review, then GO/NO-GO) and a read-only `repo-explorer`. |
| 6 | Long-running state | 1 | 2 | Git plus `history/*.jsonl`. Added a plan/progress/feature-list template with a resume checklist. |
| 7 | Verification | 2 | 2.5 | Tests run in about 1 s with one command, and `design qa` exists. Added a definition of done that requires evidence, plus a PR checklist. No evals for `plan`. |
| 8 | Context/cost | 1 | 2 | Added a repo map in AGENTS.md and an explorer agent that reads only the relevant parts of big files. No llms.txt. |
| 9 | MCP | 2 | 2 | Canva is configured over HTTP with OAuth (no secrets in the repo) and documented in the README. It can write. |
| 10 | RAG/knowledge | 2 | 2 | `library/index.db`, skill references and history provenance. No change needed. |
| 11 | Security | 1 | 2 | Previously the only protection was history plus `.gitignore` for photos. Now secret files, destructive git/rm/sudo commands and `curl \| sh` are denied deterministically. |
| 12 | CI | 0 | 1 | Added a PR template with AI disclosure and verification evidence. There are no workflows. |

## Changes
| File | Why |
|---|---|
| `AGENTS.md` (new) | Single entry point for any agent: commands, ✅/⚠️/🚫 boundaries, repo map, toolkit router, definition of done. Defers domain rules to `copilot-instructions.md`, so nothing is duplicated. |
| `CLAUDE.md` (new) | Thin `@AGENTS.md` / `@.github/copilot-instructions.md` import. |
| `.github/copilot-instructions.md` | One-line pointer to AGENTS.md. |
| `README.md` | Customisations table now lists AGENTS.md, the new agents and skill, and the guard hook. |
| `.github/hooks/bapsla-guard.json` + `scripts/hooks/agent_guard.py` (new) | Deterministic preToolUse guard. Follows the existing hook convention (`version: 1`, `python3 scripts/hooks/…`, exits 0 on any internal error). Self-test: `python3 scripts/hooks/agent_guard.py --selftest`, which runs 23 allow/deny cases. |
| `.github/agents/code-reviewer.agent.md` (new) | Maker-checker for toolchain diffs (`tools: read, search, shell`). Knows the working tree may contain unrelated owner work. |
| `.github/agents/repo-explorer.agent.md` (new) | Read-only, cheap context lookups (`tools: read, search`). |
| `.github/skills/toolchain-change/SKILL.md` (new) | The repeated workflow: scope → offline test → implement → unittest + `--offline design render --draft` + `design qa` + view preview → review. |
| `.github/agent-templates/long-task.md` (new) | Build → Verify → Checkpoint → Resume template with a deterministic check per item. |
| `.github/pull_request_template.md` (new) | Verification evidence, devotional checklist, AI disclosure. |

## Validation
- All hook JSON parses. The `agent_guard` self-test passes 23/23. Ordinary commands (`git status`, `env X=1 cmd`, `rm -rf build/tmp`) are allowed, and garbage stdin exits 0.
- `.venv/bin/python -m unittest discover -s tests` passed both times: 41 tests before the changes, and 44 after (the owner added tests concurrently).
- Relative links and `@` imports in the new and edited files resolve.

## Recommended but not done
- **CI workflow** that runs unittest on push/PR. Not added because `requirements.txt` pulls heavy optional deps (rembg, opencv) and some tests may need Chrome. First split `requirements-optional.txt`.
- **Stop or post-edit hook** that runs tests or a linter. There is no linter configured, and adding ruff would be a dependency change.
- **Large-file read cap**: tell agents to delegate files over ~350 lines to `repo-explorer`. Hooks can't reliably count lines before a `view`.
- **Golden evals** for `scripts/bapsla plan "<request>"`: 30–50 requests with their expected plan JSON. The coordinator's request parsing is the riskiest behaviour.
- **Dependency pinning** (`>=` ranges today; a lock file is needed). Turn on GitHub secret scanning and push protection if the repo is public.
- **Commit these agent files** separately once the owner's in-progress work is committed.

## How to use
- Any agent: read `AGENTS.md`. For screen requests use the `studio-coordinator` agent; for code changes use the `toolchain-change` skill, then the `code-reviewer` agent.
- If a guard deny is wrong, edit `PROTECTED_EDITS` / `DANGEROUS` in `scripts/hooks/agent_guard.py`, add a case to `REPO_SELFTEST`, and run `--selftest`.
