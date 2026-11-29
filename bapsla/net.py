"""Polite HTTP: on-disk cache, rate limiting, retries. Standard library only.

Offline mode (`bapsla --offline …` or BAPSLA_OFFLINE=1): no network at all. Cached pages are served
regardless of age; anything not cached raises OfflineError so callers can fall back to local data.
"""
from __future__ import annotations

import hashlib
import os
import time
import urllib.error
import urllib.request
from pathlib import Path

from bapsla.config import CACHE, sources

_last_request = 0.0


class OfflineError(RuntimeError):
    """Raised when a network resource is needed but offline mode is on."""


def is_offline() -> bool:
    return os.environ.get("BAPSLA_OFFLINE", "").lower() in ("1", "true", "yes")


def set_offline(flag: bool) -> None:
    os.environ["BAPSLA_OFFLINE"] = "1" if flag else ""


def _settings() -> dict:
    return sources()["http"]


def _throttle(delay: float | None = None) -> None:
    global _last_request
    delay = _settings()["min_delay_sec"] if delay is None else delay
    wait = delay - (time.monotonic() - _last_request)
    if wait > 0:
        time.sleep(wait)
    _last_request = time.monotonic()


def fetch_bytes(url: str, retries: int = 3, delay: float | None = None) -> bytes:
    if is_offline():
        raise OfflineError(f"offline mode: not fetching {url}")
    last_err: Exception | None = None
    for attempt in range(retries):
        _throttle(delay)
        req = urllib.request.Request(url, headers={"User-Agent": _settings()["user_agent"]})
        try:
            with urllib.request.urlopen(req, timeout=_settings()["timeout_sec"]) as resp:
                return resp.read()
        except urllib.error.HTTPError as e:
            if e.code in (403, 404, 410):
                raise
            last_err = e
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            last_err = e
        time.sleep(2 ** attempt)
    raise RuntimeError(f"GET {url} failed after {retries} attempts: {last_err}")


def post_json(url: str, payload: dict, headers: dict | None = None, timeout: int = 240) -> dict:
    """POST JSON (e.g. an image-generation API). Offline-aware; single attempt (not idempotent)."""
    import json
    if is_offline():
        raise OfflineError(f"offline mode: not posting to {url}")
    req = urllib.request.Request(url, data=json.dumps(payload).encode(), method="POST",
                                 headers={"Content-Type": "application/json", "User-Agent": _settings()["user_agent"],
                                          **(headers or {})})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read())


def fetch_text(url: str, max_age_sec: float | None = 6 * 3600, cache: bool = True) -> str:
    """Fetch a page, caching raw HTML under .cache/http. max_age_sec=None caches forever."""
    key = hashlib.sha1(url.encode()).hexdigest()
    path = CACHE / "http" / f"{key}.html"
    if cache and path.exists():
        age = time.time() - path.stat().st_mtime
        if max_age_sec is None or age < max_age_sec or is_offline():
            return path.read_text(encoding="utf-8", errors="replace")
    data = fetch_bytes(url).decode("utf-8", errors="replace")
    if cache:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(data, encoding="utf-8")
    return data


def download(url: str, dest: Path) -> Path:
    if dest.exists() and dest.stat().st_size > 0:
        return dest
    dest.parent.mkdir(parents=True, exist_ok=True)
    tmp = dest.with_suffix(dest.suffix + ".part")
    tmp.write_bytes(fetch_bytes(url, delay=_settings().get("image_delay_sec", 0.3)))
    tmp.replace(dest)
    return dest
