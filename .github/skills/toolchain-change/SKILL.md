---
name: toolchain-change
description: Safely change the bapsla Python toolchain, HTML/CSS templates, layouts.json or config — plan, add an offline test, implement, run tests, re-render a sample design and QA it, then get a fresh-context review. Use for any code/template/config change (bug fix, new layout, new CLI option), not for making a screen set.
---

# Toolchain change (Build → Verify → Checkpoint)

## 1 · Scope
- `git --no-pager status --short` first. The owner often has **uncommitted work**; never revert, reformat or
  "clean up" files you were not asked to touch.
- Read `.github/instructions/toolchain.instructions.md` (Python/net/history/--json rules) and, for templates,
  `screen-layouts.instructions.md`. Use the `repo-explorer` agent for "where is X" questions.
- Multi-step work: copy `.github/agent-templates/long-task.md` into the session/plan and keep it updated.

## 2 · Test first
- Add or extend a case in `tests/test_*.py` (unittest, offline). Need data? Add a small fixture under
  `tests/fixtures/` — never hit baps.org/anirdesh.com from tests.

## 3 · Implement
- Sizes, venues, layouts, palettes, tags = data (`config/`, `templates/layouts.json`), not code.
- State-changing commands write `history.record(...)`; CLI output supports `--json`.

## 4 · Verify (show the evidence)
```bash
.venv/bin/python -m unittest discover -s tests              # quote "Ran N tests … OK"
scripts/bapsla doctor                                       # if rendering/Chrome/fonts were touched
scripts/bapsla --offline design render <sample-id> --draft  # a design using what you changed (e.g. sample-kirtan)
scripts/bapsla design qa <sample-id>                        # no `fail`
```
View `designs/<sample-id>/preview.png` with the image viewer — a template change is not verified until you have
looked at it.

## 5 · Review and hand back
- Ask the `code-reviewer` agent for a GO / NO-GO on the diff; fix real findings.
- Report: files changed, test summary line, QA result, anything left undone. Do not commit unless asked.
