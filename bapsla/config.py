"""Project paths and JSON config loading."""
from __future__ import annotations

import json
import os
from functools import lru_cache
from pathlib import Path
from typing import Any

ROOT = Path(os.environ.get("BAPSLA_ROOT", Path(__file__).resolve().parent.parent))
CONFIG = ROOT / "config"
LIBRARY = ROOT / "library"
LIBRARY_DB = LIBRARY / "index.db"
LIBRARY_IMAGES = LIBRARY / "images"
CACHE = ROOT / ".cache"
CONTENT = ROOT / "content"
DESIGNS = ROOT / "designs"
HISTORY = ROOT / "history"
TEMPLATES = ROOT / "templates"
ASSETS = ROOT / "assets"


def _load(path: Path) -> Any:
    with path.open(encoding="utf-8") as fh:
        return json.load(fh)


@lru_cache(maxsize=None)
def screens() -> dict:
    return _load(CONFIG / "screens.json")["formats"]


@lru_cache(maxsize=None)
def venues() -> dict:
    return _load(CONFIG / "venues.json")


@lru_cache(maxsize=None)
def sources() -> dict:
    return _load(CONFIG / "sources.json")


@lru_cache(maxsize=None)
def tags() -> dict:
    return _load(CONFIG / "tags.json")


@lru_cache(maxsize=None)
def theme(name: str = "satsang") -> dict:
    return _load(CONFIG / "themes" / f"{name}.json")


def _no_comment(d: dict) -> dict:
    return {k: v for k, v in d.items() if not k.startswith("$")}


@lru_cache(maxsize=None)
def festivals() -> dict:
    return _no_comment(_load(CONFIG / "festivals.json"))


@lru_cache(maxsize=None)
def categories() -> dict:
    return _no_comment(_load(CONFIG / "categories.json"))


@lru_cache(maxsize=None)
def backgrounds() -> dict:
    return _no_comment(_load(CONFIG / "backgrounds.json"))


@lru_cache(maxsize=None)
def glossary() -> dict:
    path = CONFIG / "glossary.json"
    return _no_comment(_load(path)) if path.exists() else {}


def glossary_gu(title: str) -> str:
    """Gujarati headline for a well-known English topic (exact, case-insensitive match only — never translated)."""
    key = " ".join((title or "").lower().replace("’", "'").split())
    return (glossary().get("topics") or {}).get(key, "")


def layouts() -> dict:
    return _no_comment(_load(TEMPLATES / "layouts.json"))


def brands() -> dict:
    return _no_comment(_load(CONFIG / "brands.json"))


def venue_screens(venue: str | None = None) -> list[dict]:
    """Return the venue's screens, each merged with its format definition."""
    v = venues()
    venue = venue or v["default_venue"]
    if venue not in v["venues"]:
        raise KeyError(f"Unknown venue '{venue}'. Known: {', '.join(v['venues'])}")
    fmts = screens()
    out = []
    for s in v["venues"][venue]["screens"]:
        fmt = fmts[s["format"]]
        out.append({**fmt, **s})
    return out


def rel(path: Path | str) -> str:
    """Path relative to the project root (for portable history records)."""
    p = Path(path).resolve()
    try:
        return str(p.relative_to(ROOT))
    except ValueError:
        return str(p)
