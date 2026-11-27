#!/usr/bin/env python3
"""Copilot hook handler: records session activity in history/sessions.jsonl and protects history files.

Usage (from .github/hooks/bapsla-history.json):  history_hook.py <event>
Reads the hook payload (JSON) from stdin. Never fails the agent: any error -> exit 0 silently.
"""
from __future__ import annotations

import json
import os
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SESSIONS = ROOT / "history" / "sessions.jsonl"
_TARGET = r"(?:history/[\w.*-]*(?:\.jsonl)?|history/?(?=[\s'\";]|$)|library/index\.db)"
# Destructive only when the destructive command itself targets a protected path (same shell segment),
# or output is redirected over it. Reading and appending (>>) stay allowed.
DESTRUCTIVE_ON_TARGET = re.compile(
    r"\b(?:rm|truncate|mv|shred|unlink|cp)\b[^;&|\n]*" + _TARGET
    + r"|(?<!>)>\s*" + _TARGET
    + r"|sqlite3[^;&|\n]*index\.db[^;&|\n]*\b(?:drop|delete)\b", re.I)
INTERESTING_TOOLS = re.compile(r"bapsla|canva|design|library", re.I)


def _write(entry: dict) -> None:
    if os.environ.get("BAPSLA_HOOK_DRYRUN"):
        return
    SESSIONS.parent.mkdir(parents=True, exist_ok=True)
    entry = {"ts": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"), "stream": "sessions",
             "source": "hooks", **entry}
    with SESSIONS.open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")


def _args(payload: dict) -> dict:
    raw = payload.get("toolArgs") or payload.get("tool_input") or payload.get("toolInput") or {}
    if isinstance(raw, str):
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return {"raw": raw}
    return raw if isinstance(raw, dict) else {"raw": raw}


def main() -> int:
    event = sys.argv[1] if len(sys.argv) > 1 else "unknown"
    try:
        payload = json.loads(sys.stdin.read() or "{}")
    except json.JSONDecodeError:
        payload = {}
    tool = payload.get("toolName") or payload.get("tool_name") or ""
    args = _args(payload)

    if event == "preToolUse":
        text = json.dumps(args, ensure_ascii=False)
        path = str(args.get("path") or args.get("file_path") or "")
        cmd = args.get("command") if isinstance(args.get("command"), str) else (args.get("raw") or "")
        if (cmd and DESTRUCTIVE_ON_TARGET.search(cmd)) or (
                re.match(r"(edit|create|write)", tool or "", re.I) and re.search(r"history/[\w.-]*\.jsonl$", path)):
            _write({"action": "blocked", "tool": tool, "reason": "attempt to delete/overwrite recorded history"})
            print(json.dumps({"permissionDecision": "deny",
                              "permissionDecisionReason": "history/*.jsonl and library/index.db are append-only "
                                                          "project records; use `scripts/bapsla history log` instead."}))
        return 0

    if event == "userPromptSubmitted":
        prompt = payload.get("prompt") or ""
        _write({"action": "prompt", "session_id": payload.get("sessionId"), "prompt": prompt[:600],
                "truncated": len(prompt) > 600})
    elif event == "postToolUse":
        text = json.dumps(args, ensure_ascii=False)
        if INTERESTING_TOOLS.search(tool) or "scripts/bapsla" in text or "designs/" in text:
            _write({"action": "tool", "tool": tool, "args": text[:400]})
    elif event in ("sessionStart", "sessionEnd"):
        _write({"action": event, "session_id": payload.get("sessionId"),
                "reason": payload.get("reason") or payload.get("source")})
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception:  # hooks must never break the agent
        sys.exit(0)
