"""Append-only project history (JSON Lines).

Every meaningful action — library syncs, content lookups, design renders, QA
results, Canva publishes, agent sessions — is recorded in history/*.jsonl so
the team can see what was produced, from which sources, and avoid repeating
the same photos week after week.
"""
from __future__ import annotations

import getpass
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

from bapsla.config import HISTORY

STREAMS = ("designs", "library", "content", "canva", "sessions", "feedback")


def _stream_path(stream: str) -> Path:
    if stream not in STREAMS:
        raise ValueError(f"Unknown history stream '{stream}'. Use one of {STREAMS}")
    HISTORY.mkdir(parents=True, exist_ok=True)
    return HISTORY / f"{stream}.jsonl"


def record(stream: str, action: str, **data: Any) -> dict:
    entry = {
        "ts": datetime.now(timezone.utc).astimezone().isoformat(timespec="seconds"),
        "stream": stream,
        "action": action,
        "actor": os.environ.get("BAPSLA_ACTOR") or getpass.getuser(),
        **data,
    }
    with _stream_path(stream).open("a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False, default=str) + "\n")
    return entry


def read(stream: str | None = None, limit: int = 50, action: str | None = None,
         contains: str | None = None) -> list[dict]:
    streams: Iterable[str] = [stream] if stream else STREAMS
    rows: list[dict] = []
    for s in streams:
        p = _stream_path(s)
        if not p.exists():
            continue
        for line in p.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError:
                continue
            if action and row.get("action") != action:
                continue
            if contains and contains.lower() not in line.lower():
                continue
            rows.append(row)
    rows.sort(key=lambda r: r.get("ts", ""))
    return rows[-limit:] if limit else rows
