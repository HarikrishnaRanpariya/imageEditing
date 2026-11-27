"""Cutouts: background removal for darshan subjects (the team's signature Canva style), with safety rails.

Pipeline: rembg (ISNet, ONNX, offline after first model download)  →  alpha cleanup
  1. keep only the main subject (largest connected component + parts touching it)
  2. fill every interior hole (a murti or guru must never have see-through patches)
  3. feather the edge 1–2 px (no jaggies on LED)  4. fade the base so the subject "stands" in the scene
Quality gate (cutout_qa): rejects cutouts with low coverage, many fragments, thin attachments (chair rails, frames,
props the model kept) or a face cut off — the renderer
then falls back to the framed photo. Pixels of the subject are never altered: only the alpha channel changes.
"""
from __future__ import annotations

import os
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

from bapsla import config

MODEL = "isnet-general-use"
GATE_VERSION = 3  # bump when the quality gate changes so cached decisions are re-evaluated


def _session():
    os.environ.setdefault("U2NET_HOME", str(config.ASSETS / "models"))
    from rembg import new_session  # optional dependency
    return new_session(MODEL)


_SESSION = None


def available() -> bool:
    try:
        import rembg  # noqa: F401
        return True
    except ImportError:
        return False


def clean_alpha(alpha: np.ndarray, feather: float = 1.4, base_fade: float = 0.10) -> tuple[np.ndarray, dict]:
    import cv2
    a = alpha.astype(np.float32) / 255
    solid = (a > 0.5).astype(np.uint8)
    n, lab, stats, _ = cv2.connectedComponentsWithStats(solid, 8)
    if n <= 1:
        return np.zeros_like(alpha), {"coverage": 0.0, "fragments": 0, "holes_filled": 0}
    main = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    keep = lab == main
    # Small parts that sit within the main subject's bounding box (garland tips, fingers) are kept.
    x, y, w, h = stats[main, :4]
    for i in range(1, n):
        if i == main:
            continue
        cx, cy, cw, ch, area = stats[i]
        inside = cx >= x - 4 and cy >= y - 4 and cx + cw <= x + w + 4 and cy + ch <= y + h + 4
        if inside and area > stats[main, cv2.CC_STAT_AREA] * 0.002:
            keep |= lab == i
    frag = int(n - 1)
    # Fill interior holes: flood-fill the background from the border; anything unreached is inside the subject.
    m = keep.astype(np.uint8) * 255
    ff = m.copy()
    mask = np.zeros((m.shape[0] + 2, m.shape[1] + 2), np.uint8)
    cv2.floodFill(ff, mask, (0, 0), 255)
    holes = cv2.bitwise_not(ff)
    filled = cv2.bitwise_or(m, holes)
    holes_px = int((holes > 0).sum())
    out = filled.astype(np.float32) / 255
    # Keep the model's soft edge where it agrees with the cleaned mask (hair/cloth fringes), solid inside.
    edge = cv2.dilate(filled, np.ones((5, 5), np.uint8)) - cv2.erode(filled, np.ones((5, 5), np.uint8))
    out = np.where(edge > 0, np.minimum(out, np.clip(a * 1.2, 0, 1)), out)
    out = np.asarray(Image.fromarray((out * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(feather)),
                     np.float32) / 255
    if base_fade:
        ys = np.where(filled.any(axis=1))[0]
        if len(ys):
            y0, y1 = ys[0], ys[-1]
            start = y1 - (y1 - y0) * base_fade
            ramp = np.clip((start - np.arange(out.shape[0])) / max(1.0, y1 - start) + 1, 0, 1)
            out *= ramp[:, None]
    cov = float((filled > 0).mean())
    return (out * 255).astype(np.uint8), {"coverage": round(cov, 3), "fragments": frag, "holes_filled": holes_px}


def appendage_fraction(solid: np.ndarray, frac: float = 0.04) -> float:
    """Share of the subject that only survives as thin structures (rails, frames, sticks) — a morphological opening
    at ~4% of the cut's size keeps the body; whatever is not near the opened body is an appendage."""
    import cv2
    m = solid.astype(np.uint8)
    if not m.any():
        return 0.0
    k = max(5, int(min(m.shape) * frac))
    kern = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k))
    opened = cv2.morphologyEx(m, cv2.MORPH_OPEN, kern)
    n, lab, st, _ = cv2.connectedComponentsWithStats(opened, 8)
    if n <= 1:
        return 1.0
    body = cv2.dilate((lab == 1 + int(np.argmax(st[1:, cv2.CC_STAT_AREA]))).astype(np.uint8), kern)
    return float((m & (1 - body)).sum() / m.sum())


def cutout_qa(stats: dict, faces: list | None, alpha: np.ndarray) -> list[str]:
    issues = []
    if stats["coverage"] < 0.06:
        issues.append("subject too small / not found")
    if stats["fragments"] > 25:
        issues.append(f"{stats['fragments']} fragments — busy background, cut unreliable")
    h, w = alpha.shape
    solid = alpha > 128
    ys, xs = np.where(solid)
    if len(ys):
        app = appendage_fraction(solid[ys.min():ys.max() + 1, xs.min():xs.max() + 1])
        stats["appendages"] = round(app, 3)
        if app > 0.025:
            issues.append(f"thin attachments in the cut ({app:.1%}: chair/frame/props kept by the model)")
    edge = max(2, int(min(h, w) * 0.01))
    touches = [name for name, band in (("left", solid[:, :edge]), ("right", solid[:, -edge:]), ("top", solid[:edge, :]))
               if band.mean() > 0.02]
    if touches:
        issues.append(f"subject cut off by the photo's {'/'.join(touches)} edge (would look clipped)")
    for fx, fy, fw, fh in faces or []:
        x0, y0 = int(fx * w), int(fy * h)
        x1, y1 = int((fx + fw) * w), int((fy + fh) * h)
        region = alpha[max(0, y0):y1, max(0, x0):x1]
        if region.size and (region > 128).mean() < 0.85:
            issues.append("a face is not fully inside the cutout")
            break
    return issues


def make_cutout(src: Path, dest: Path, faces: list | None = None) -> dict:
    """Create dest (RGBA PNG). Returns stats + issues; caller must not use the cutout if issues is non-empty."""
    global _SESSION
    from rembg import remove
    if _SESSION is None:
        _SESSION = _session()
    with Image.open(src) as im:
        rgb = im.convert("RGB")
    raw = remove(rgb, session=_SESSION, only_mask=True, post_process_mask=True)
    alpha, stats = clean_alpha(np.asarray(raw.convert("L")))
    issues = cutout_qa(stats, faces, alpha)
    out = rgb.copy()
    out.putalpha(Image.fromarray(alpha))
    bbox = out.getbbox()
    if bbox:
        out = out.crop(bbox)
    dest.parent.mkdir(parents=True, exist_ok=True)
    out.save(dest)
    return {**stats, "issues": issues, "size": out.size, "bbox_in_source": bbox}


def cutout_for(media_id: str, src: Path, faces: list | None = None) -> tuple[Path | None, dict]:
    """Cached cutout for a library photo (None + reason when the quality gate rejects it)."""
    dest = config.CACHE / "cutouts" / f"{media_id}.png"
    meta = dest.with_suffix(".json")
    import json
    info = json.loads(meta.read_text()) if dest.exists() and meta.exists() else {}
    if info.get("gate") == GATE_VERSION and meta.stat().st_mtime >= src.stat().st_mtime:
        pass
    else:
        info = {**make_cutout(src, dest, faces), "gate": GATE_VERSION}
        meta.write_text(json.dumps(info))
    return (None if info["issues"] else dest), info
