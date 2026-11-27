"""Local, curated design research links."""
from __future__ import annotations

import json
import sqlite3
from urllib.parse import urlsplit

from bapsla import config, history

DB = config.LIBRARY / "research.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS resources (
    url TEXT PRIMARY KEY,
    title TEXT NOT NULL,
    tags TEXT NOT NULL,
    notes TEXT NOT NULL,
    added_at TEXT NOT NULL DEFAULT (strftime('%Y-%m-%dT%H:%M:%SZ', 'now'))
)
"""


def add(url: str, title: str, tags: list[str], notes: str) -> dict:
    url, title = url.strip(), title.strip()
    parsed = urlsplit(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname or parsed.username or parsed.password:
        raise ValueError("URL must be an HTTP(S) link without credentials")
    if not title:
        raise ValueError("Title must not be empty")
    tags = list(dict.fromkeys(tag.strip() for tag in tags if tag.strip()))
    DB.parent.mkdir(parents=True, exist_ok=True)
    try:
        with sqlite3.connect(DB) as con:
            con.execute(SCHEMA)
            con.execute("INSERT INTO resources (url, title, tags, notes) VALUES (?, ?, ?, ?)",
                        (url, title, json.dumps(tags, ensure_ascii=False), notes.strip()))
    except sqlite3.IntegrityError as e:
        raise ValueError(f"Resource already saved: {url}") from e
    except sqlite3.Error as e:
        raise RuntimeError(f"Could not save research resource: {e}") from e
    history.record("feedback", "research-add", url=url, title=title)
    return {"url": url, "title": title, "tags": tags, "notes": notes.strip()}


def search(query: str = "") -> list[dict]:
    if not DB.exists():
        return []
    try:
        with sqlite3.connect(DB) as con:
            con.row_factory = sqlite3.Row
            rows = con.execute(
                "SELECT url, title, tags, notes, added_at FROM resources "
                "WHERE instr(lower(title || ' ' || url || ' ' || tags || ' ' || notes), lower(?)) > 0 "
                "ORDER BY added_at DESC, rowid DESC", (query.strip(),)).fetchall()
    except sqlite3.Error as e:
        raise RuntimeError(f"Could not search research resources: {e}") from e
    return [{**dict(row), "tags": json.loads(row["tags"])} for row in rows]
