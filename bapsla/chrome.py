"""Headless Chromium rendering (screenshots + DOM dump for text-fit QA)."""
from __future__ import annotations

import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from PIL import Image

CHROME_CANDIDATES = [
    "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome",
    "/Applications/Microsoft Edge.app/Contents/MacOS/Microsoft Edge",
    "/Applications/Chromium.app/Contents/MacOS/Chromium",
]


def chrome_path() -> str:
    env = os.environ.get("BAPSLA_CHROME")
    if env:
        return env
    for c in CHROME_CANDIDATES:
        if Path(c).exists():
            return c
    for name in ("google-chrome", "chromium", "chromium-browser", "msedge"):
        found = shutil.which(name)
        if found:
            return found
    raise RuntimeError("Chrome/Chromium not found. Set BAPSLA_CHROME to a Chromium-based browser binary.")


def _chrome(args: list[str], w: int, h: int, url: str, timeout: int = 90,
            profile: Path | None = None) -> subprocess.CompletedProcess:
    profile = profile or Path(tempfile.gettempdir()) / "bapsla-chrome-profile"
    cmd = [chrome_path(), "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run",
           "--no-default-browser-check", "--allow-file-access-from-files", "--force-device-scale-factor=1",
           f"--user-data-dir={profile}", f"--window-size={w},{h}", "--virtual-time-budget=10000",
           "--run-all-compositor-stages-before-draw", *args, url]
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)


def screenshot(html_path: Path, png_path: Path, w: int, h: int) -> list[str]:
    warnings = []
    png_path.parent.mkdir(parents=True, exist_ok=True)
    res = _chrome([f"--screenshot={png_path}"], w, h, html_path.resolve().as_uri())
    if not png_path.exists():
        raise RuntimeError(f"Chrome screenshot failed: {res.stderr[-800:]}")
    with Image.open(png_path) as im:
        if im.size != (w, h):
            warnings.append(f"chrome produced {im.size}, normalised to {(w, h)}")
            fixed = im.convert("RGB").crop((0, 0, min(w, im.width), min(h, im.height)))
            if fixed.size != (w, h):
                fixed = fixed.resize((w, h), Image.Resampling.LANCZOS)
            fixed.save(png_path)
    return warnings


def dump_dom(html_path: Path, w: int, h: int) -> str:
    return _chrome(["--dump-dom"], w, h, html_path.resolve().as_uri()).stdout


# ---------------------------------------------------------------- image slots
