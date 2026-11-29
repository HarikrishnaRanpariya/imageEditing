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
            profile: Path | None = None, scale: int = 1) -> subprocess.CompletedProcess:
    profile = profile or Path(tempfile.gettempdir()) / "bapsla-chrome-profile"
    cmd = [chrome_path(), "--headless=new", "--disable-gpu", "--hide-scrollbars", "--no-first-run",
           "--no-default-browser-check", "--allow-file-access-from-files", f"--force-device-scale-factor={scale}",
           "--force-color-profile=srgb", "--font-render-hinting=none",
           f"--user-data-dir={profile}", f"--window-size={w},{h}", "--virtual-time-budget=10000",
           "--run-all-compositor-stages-before-draw", *args, url]
    return subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)


def screenshot(html_path: Path, png_path: Path, w: int, h: int, supersample: int = 1) -> list[str]:
    """Capture exactly w×h CSS px. `supersample` > 1 rasterises at that device scale (finer anti-aliasing of
    thin gold keylines, curved ornament and Gujarati matras) and downsamples once with a box/area filter."""
    from bapsla.colour import save_png
    warnings = []
    png_path.parent.mkdir(parents=True, exist_ok=True)
    tmp = png_path.with_name(png_path.stem + ".capture.png")
    tmp.unlink(missing_ok=True)  # never mistake a stale file for a successful capture
    ss = max(1, int(supersample))
    res = _chrome([f"--screenshot={tmp}"], w, h, html_path.resolve().as_uri(), scale=ss)
    if not tmp.exists():
        raise RuntimeError(f"Chrome screenshot failed: {res.stderr[-800:]}")
    with Image.open(tmp) as im:
        img = im.convert("RGB")
    if img.size != (w * ss, h * ss):
        warnings.append(f"capture-size: chrome produced {img.size} for {(w * ss, h * ss)} - cropped/padded, check layout")
        fixed = Image.new("RGB", (w * ss, h * ss))
        fixed.paste(img.crop((0, 0, min(w * ss, img.width), min(h * ss, img.height))))
        img = fixed
    if ss > 1:
        img = img.reduce(ss)  # exact box filter: each output px = mean of its ss×ss samples (no ringing)
    save_png(img, png_path)
    tmp.unlink(missing_ok=True)
    return warnings


def dump_dom(html_path: Path, w: int, h: int) -> str:
    return _chrome(["--dump-dom"], w, h, html_path.resolve().as_uri()).stdout


# ---------------------------------------------------------------- image slots
