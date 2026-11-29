# Long-task plan & progress (copy into the session, a scratch file, or the PR description)

Pattern: **Build → Verify → Checkpoint → Resume**. Keep this current so a fresh session (or a zero-context
reviewer) can pick up exactly where you left off. Leave the copy uncommitted or delete it when done.

## Goal
<one sentence: what "done" looks like for the user>

## Constraints
- Files I must not touch (e.g. the owner's uncommitted work from `git status`): …
- Rules that apply: AGENTS.md · .github/copilot-instructions.md · relevant `.github/instructions/*`

## Feature list (each item has a deterministic check)
| # | Item | Check (command / evidence) | Status |
|---|------|----------------------------|--------|
| 1 | … | `.venv/bin/python -m unittest discover -s tests` → OK | todo |
| 2 | … | `scripts/bapsla design qa <id>` → no fail; preview viewed | todo |

## Progress log (append; newest last)
- YYYY-MM-DD HH:MM — did … · verified with … · next: …

## Decisions & open questions
- …

## Resume checklist
1. Read this file, `git --no-pager status --short`, recent history (`scripts/bapsla history show --limit 10`).
2. Re-run the checks of every item marked done before building on it.
