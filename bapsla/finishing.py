"""Finishing: Photoshop-style adjustment layers with protective layer masks, and output profiles.

Model (mirrors Photoshop/Lightroom):
  rendered layout  ─►  [grade] [bloom] [light leak] [bokeh] [vignette] [grain] [sharpen]  ─►  final
                            each blended through MASK = 1 − feathered(protected regions)
Protected regions come from the live DOM (darshan photos, murti windows, org artwork), so the finishing can
make a backdrop feel premium without ever recolouring Bhagwan, the Gurus or official art.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

from bapsla import config
from bapsla.colour import save_png


@lru_cache(maxsize=None)
def looks() -> dict:
    data = json.loads((config.CONFIG / "looks.json").read_text(encoding="utf-8"))
    return {k: v for k, v in data.items() if not k.startswith("$")}


def protect_mask(size: tuple[int, int], rects: list[list[int]], feather: int = 18) -> np.ndarray:
    """1.0 where effects may apply, exactly 0.0 over every protected region; the feather lies entirely OUTSIDE
    the region (Photoshop "feather outward"), so not a single darshan pixel receives any part of an effect."""
    m = Image.new("L", size, 255)
    d = ImageDraw.Draw(m)
    hard = Image.new("L", size, 255)
    dh = ImageDraw.Draw(hard)
    silhouettes = []
    for r in rects:
        x, y, w, h = r[:4]
        if len(r) > 4 and r[4]:
            silhouettes.append(r)  # cutout: protect its alpha, not its box
            continue
        # Gaussian(σ = feather/2) reaches ~0 at 2σ: grow the hard zone by `feather` so the ramp ends at the edge.
        d.rectangle((x - feather, y - feather, x + w + feather, y + h + feather), fill=0)
        dh.rectangle((x, y, x + w - 1, y + h - 1), fill=0)
    if feather:
        m = m.filter(ImageFilter.GaussianBlur(feather / 2))
    arr = np.minimum(np.asarray(m, dtype=np.float32), np.asarray(hard, dtype=np.float32)) / 255.0
    for x, y, w, h, path in silhouettes:
        try:
            with Image.open(path) as im:
                a = im.getchannel("A").resize((max(1, w), max(1, h)), Image.Resampling.LANCZOS)
        except (OSError, ValueError):
            # Unreadable alpha: fail closed — protect the whole box rather than leave the subject exposed.
            a = Image.new("L", (max(1, w), max(1, h)), 255)
        visible = np.asarray(a, np.uint8) > 0
        # Soft edge grown outward from the silhouette; every visible alpha pixel is fully protected.
        soft = np.asarray(a.filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(3)), np.float32) / 255
        aa = np.where(visible, 1.0, np.clip(soft * 1.6, 0, 1))
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(size[0], x + w), min(size[1], y + h)
        if x1 > x0 and y1 > y0:
            sub = aa[y0 - y:y1 - y, x0 - x:x1 - x]
            arr[y0:y1, x0:x1] = np.minimum(arr[y0:y1, x0:x1], 1 - sub)
    return arr[..., None]


def _dither(h: int, w: int, seed: int = 11) -> np.ndarray:
    """Triangular-PDF dither of ±1 LSB: breaks 8-bit banding in long dark gradients on LED walls / streams."""
    rng = np.random.default_rng(seed)
    return ((rng.random((h, w, 1), np.float32) + rng.random((h, w, 1), np.float32) - 1.0) / 255.0)


def _screen(a: np.ndarray, b: np.ndarray) -> np.ndarray:
    return 1 - (1 - a) * (1 - b)


def _grade(x: np.ndarray, op: dict) -> np.ndarray:
    lift = np.array(op.get("lift", [0, 0, 0]), np.float32)
    gamma = np.array(op.get("gamma", [1, 1, 1]), np.float32)
    gain = np.array(op.get("gain", [1, 1, 1]), np.float32)
    y = np.clip(x * gain, 0, 1)
    y = y * (1 - lift) + lift
    y = np.power(np.clip(y, 1e-6, 1), 1 / gamma)
    sat = op.get("saturation", 1.0)
    if sat != 1.0:
        luma = (y * np.array([0.2126, 0.7152, 0.0722], np.float32)).sum(axis=2, keepdims=True)
        y = luma + (y - luma) * sat
    st = op.get("split_tone")
    if st:
        luma = (y * np.array([0.2126, 0.7152, 0.0722], np.float32)).sum(axis=2, keepdims=True)
        sh = np.array(st["shadows"], np.float32) / 255
        hi = np.array(st["highlights"], np.float32) / 255
        tint = sh * (1 - luma) + hi * luma
        # hue shift toward the tint (luminance-neutral): shadows → cool, highlights → warm
        y = y + (tint - tint.mean(axis=2, keepdims=True)) * st.get("amount", 0.1)
    return np.clip(y, 0, 1)


def _bloom(x: np.ndarray, op: dict) -> np.ndarray:
    luma = x.max(axis=2, keepdims=True)
    hi = np.clip((luma - op.get("threshold", 0.7)) / (1 - op.get("threshold", 0.7) + 1e-6), 0, 1) * x
    im = Image.fromarray((hi * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(op.get("radius", 24)))
    glow = np.asarray(im, np.float32) / 255 * op.get("strength", 0.3)
    return _screen(x, glow)


def _radial(h: int, w: int, cx: float, cy: float, radius: float, roundness: float = 1.0) -> np.ndarray:
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    dx = (xx / w - cx) / (radius * (1 if roundness >= 1 else roundness + (1 - roundness) * h / w))
    dy = (yy / h - cy) / radius
    return np.sqrt(dx * dx + dy * dy)[..., None]


def _light_leak(x: np.ndarray, op: dict) -> np.ndarray:
    h, w = x.shape[:2]
    cx, cy = op.get("center", [0.9, 0.1])
    d = _radial(h, w, cx, cy, op.get("radius", 0.5))
    a = np.clip(1 - d, 0, 1) ** 2 * op.get("strength", 0.2)
    col = np.array(op.get("color", [255, 180, 90]), np.float32) / 255
    return _screen(x, a * col)


def _bokeh(x: np.ndarray, op: dict) -> np.ndarray:
    h, w = x.shape[:2]
    rng = np.random.default_rng(op.get("seed", 1))
    layer = Image.new("RGB", (w, h), (0, 0, 0))
    d = ImageDraw.Draw(layer)
    col = tuple(op.get("color", [255, 200, 120]))
    for _ in range(op.get("count", 40)):
        r = rng.uniform(op.get("min_r", 8), op.get("max_r", 40))
        cx, cy = rng.uniform(0, w), rng.uniform(0, h)
        k = rng.uniform(0.35, 1.0)
        d.ellipse((cx - r, cy - r, cx + r, cy + r), fill=tuple(int(c * k) for c in col))
    layer = layer.filter(ImageFilter.GaussianBlur(3.5))
    return _screen(x, np.asarray(layer, np.float32) / 255 * op.get("strength", 0.3))


def _vignette(x: np.ndarray, op: dict) -> np.ndarray:
    h, w = x.shape[:2]
    d = _radial(h, w, 0.5, 0.5, 0.75, op.get("roundness", 0.7))
    v = 1 - np.clip((d - 0.55) / 0.6, 0, 1) ** 1.6 * op.get("strength", 0.3)
    return x * v


def _grain(x: np.ndarray, op: dict) -> np.ndarray:
    h, w = x.shape[:2]
    rng = np.random.default_rng(7)
    size = op.get("size", 1.2)
    g = rng.normal(0, 1, (int(h / size) + 1, int(w / size) + 1)).astype(np.float32)
    g = np.asarray(Image.fromarray(((g * 40) + 128).clip(0, 255).astype(np.uint8)).resize((w, h), Image.BILINEAR),
                   np.float32)[..., None] / 255 - 0.5
    # Overlay-like: strongest in midtones, invisible in pure black/white
    mid = 4 * x * (1 - x)
    return np.clip(x + g * op.get("amount", 0.02) * 2 * mid, 0, 1)


def _sharpen(img: Image.Image, op: dict) -> Image.Image:
    return img.filter(ImageFilter.UnsharpMask(radius=op.get("radius", 1.4), percent=op.get("percent", 60), threshold=2))


OPS = {"grade": _grade, "bloom": _bloom, "light_leak": _light_leak, "bokeh": _bokeh, "vignette": _vignette,
       "grain": _grain}


def apply_look(png: Path, look: str, protect: list[list[int]] | None = None, feather: int = 18) -> dict:
    """Apply a look in place (keeps the un-finished render as <name>.raw.png for comparison/undo)."""
    spec = looks().get(look)
    if spec is None:
        raise KeyError(f"Unknown look '{look}'. Known: {', '.join(looks())}")
    if not spec["ops"]:
        return {"look": look, "ops": 0}
    raw = png.with_suffix(".raw.png")
    with Image.open(png) as im:
        base = im.convert("RGB")
    save_png(base, raw)
    x = np.asarray(base, np.float32) / 255
    mask = protect_mask(base.size, protect or [], feather)
    y = x
    for op in spec["ops"]:
        fn = OPS.get(op["op"])
        if fn:
            y = fn(y, op)
    for op in spec["ops"]:
        if op["op"] == "sharpen":
            # Unsharp Mask for text/ornament crispness — through the mask like every other layer, so photos that
            # were already resampled (and lightly sharpened) never get a second, haloing sharpen.
            y8 = Image.fromarray((np.clip(y, 0, 1) * 255 + 0.5).astype(np.uint8))
            y = np.asarray(_sharpen(y8, op), np.float32) / 255
    out = x * (1 - mask) + (y + _dither(*y.shape[:2])) * mask
    img = Image.fromarray((np.clip(out, 0, 1) * 255 + 0.5).astype(np.uint8))
    save_png(img, png)
    return {"look": look, "ops": len(spec["ops"]), "protected_regions": len(protect or [])}


# ---------------------------------------------------------------- output profiles (display calibration)

PROFILES = {
    "led": {"label": "LED wall (master)", "gamma": 1.0, "contrast": 1.0, "black": 0.0},
    "projector": {"label": "Projector — lifted midtones, more contrast", "gamma": 0.9, "contrast": 1.08, "black": 0.0},
    "stream": {"label": "Livestream / broadcast safe (16–235 levels)", "gamma": 1.0, "contrast": 1.0, "black": 16 / 255,
               "white": 235 / 255},
}


def apply_profile(img: Image.Image, profile: str) -> Image.Image:
    p = PROFILES[profile]
    x = np.asarray(img.convert("RGB"), np.float32) / 255
    x = np.power(x, p.get("gamma", 1.0))
    x = (x - 0.5) * p.get("contrast", 1.0) + 0.5
    lo, hi = p.get("black", 0.0), p.get("white", 1.0)
    x = lo + np.clip(x, 0, 1) * (hi - lo)
    return Image.fromarray((x * 255 + 0.5).astype(np.uint8))
