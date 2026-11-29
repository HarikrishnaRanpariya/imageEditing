"""Real BAPS mandirs (config/mandirs.json, from the BAPS Global Network pages).

Faithfulness rule: when a design shows "the mandir", it shows a real one — its official photograph, or a silhouette
traced from that photograph (`silhouette`). Generic ornament skylines are decoration only and are never presented as
a particular mandir.
"""
from __future__ import annotations

import hashlib
import json
import re
from functools import lru_cache
from pathlib import Path

import numpy as np
from PIL import Image

from bapsla import config, net

DIR = config.ROOT / "library" / "mandirs"


@lru_cache(maxsize=None)
def registry() -> dict:
    return json.loads((config.CONFIG / "mandirs.json").read_text(encoding="utf-8"))["mandirs"]


def get(mandir_id: str) -> dict:
    reg = registry()
    if mandir_id not in reg:
        raise KeyError(f"unknown mandir '{mandir_id}'. Known: {', '.join(reg)} (add real ones to config/mandirs.json)")
    return {"id": mandir_id, **reg[mandir_id]}


def photo(mandir_id: str, view: str | None = None) -> Path:
    """Official photo, downloaded once and converted to sRGB (colour-space only). `view` selects another verified
    photo of the same mandir from its `views` (e.g. "front": a frontal elevation), local `file` or `photo_url`."""
    from bapsla.colour import srgb_icc, to_srgb
    rec = get(mandir_id)
    if view:
        v = (rec.get("views") or {}).get(view)
        if not v:
            raise KeyError(f"{mandir_id} has no '{view}' view (config/mandirs.json → views)")
        key = hashlib.sha1(json.dumps(v, sort_keys=True).encode()).hexdigest()[:8]
        out = DIR / f"{mandir_id}-{view}-{key}.png"
        if not out.exists():
            src = config.ROOT / v["file"] if v.get("file") else net.download(v["photo_url"], DIR / f"{mandir_id}-{view}.download")
            if not src.exists():
                raise FileNotFoundError(f"{src} missing — copy the {view} photo of {mandir_id} there (see SETUP.md)")
            with Image.open(src) as im:
                img = to_srgb(im)
            if max(img.size) < 1600:  # small source: enlarge for a smooth trace (used for the silhouette only)
                k = 1600 / max(img.size)
                img = img.resize((round(img.width * k), round(img.height * k)), Image.Resampling.LANCZOS)
            out.parent.mkdir(parents=True, exist_ok=True)
            img.save(out, "PNG", icc_profile=srgb_icc())
        return out
    out = DIR / f"{mandir_id}.jpg"
    if not out.exists():
        raw = DIR / f"{mandir_id}.download"
        net.download(rec["photo_url"], raw)
        with Image.open(raw) as im:
            img = to_srgb(im)
        out.parent.mkdir(parents=True, exist_ok=True)
        img.save(out, "JPEG", quality=95, subsampling=0, icc_profile=srgb_icc())
        raw.unlink(missing_ok=True)
    return out


def add_view(mandir_id: str, view: str, file: Path, symmetric: bool = False, white_bg: bool = False,
             source: str = "") -> dict:
    """Register another verified photo of a real mandir (e.g. a frontal elevation) — copied into library/mandirs
    (local, git-ignored) and recorded in config/mandirs.json → views."""
    import shutil
    get(mandir_id)
    if not re.fullmatch(r"[a-z0-9-]{2,30}", view):
        raise ValueError("view: lowercase letters, digits, dashes")
    dest = DIR / f"{mandir_id}-{view}-source{Path(file).suffix.lower() or '.png'}"
    dest.parent.mkdir(parents=True, exist_ok=True)
    if Path(file).resolve() != dest.resolve():
        shutil.copyfile(file, dest)
    # refresh only this view's derived files (exact names — never another view sharing the prefix)
    own = re.compile(rf"{re.escape(mandir_id)}-{re.escape(view)}-([0-9a-f]{{8}}|silhouette-v\d+-[0-9a-f]{{8}})\.png")
    for old in DIR.glob(f"{mandir_id}-{view}-*.png"):
        if own.fullmatch(old.name):
            old.unlink(missing_ok=True)
    cfg_path = config.CONFIG / "mandirs.json"
    cfg = json.loads(cfg_path.read_text(encoding="utf-8"))
    entry = {"file": config.rel(dest), "source": source or f"{view} view of {cfg['mandirs'][mandir_id]['name']}"}
    if white_bg:
        entry["background"] = "white"
    if symmetric:
        entry["symmetric"] = True
    cfg["mandirs"][mandir_id].setdefault("views", {})[view] = entry
    cfg_path.write_text(json.dumps(cfg, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    registry.cache_clear()
    from bapsla import history
    history.record("library", "mandir-view", mandir=mandir_id, view=view, **entry)
    return {"id": mandir_id, "view": view, **entry}


def _view_mask(mandir_id: str, view: str | None, src: Path) -> np.ndarray:
    """Building mask. Cut-out photos on a plain white ground are thresholded (exact); others use the matting model.
    Views verified as symmetrical (a frontal elevation) are mirror-averaged about the building's axis, which evens
    out perspective / lens asymmetry without changing what is there."""
    v = ((get(mandir_id).get("views") or {}).get(view) or {}) if view else {}
    if v.get("background") == "white":
        import cv2
        with Image.open(src) as im:
            a = np.asarray(im.convert("RGB"), np.int16)
        m = ((a.min(axis=2) < 232) | (a.max(axis=2) - a.min(axis=2) > 18)).astype(np.uint8) * 255
        m = cv2.morphologyEx(m, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
        n, lab, stats, _ = cv2.connectedComponentsWithStats(m)
        if n > 1:
            m = (lab == 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))).astype(np.uint8) * 255
    else:
        from bapsla import plates
        m = plates.subject_mask(f"mandir-{mandir_id}{'-' + view if view else ''}", src)
    if v.get("symmetric"):
        cols = np.nonzero((m > 128).any(axis=0))[0]
        c = (cols.min() + cols.max()) / 2
        w = m.shape[1]
        xs = np.clip(np.round(2 * c - np.arange(w)).astype(int), 0, w - 1)
        m = (((m.astype(np.float32) + m[:, xs].astype(np.float32)) / 2) >= 128).astype(np.uint8) * 255
    return m


def skyline_from_mask(mask: np.ndarray, smooth: int = 3) -> np.ndarray:
    """Roofline silhouette: for every column, solid from the building's highest pixel down to the bottom.
    Keeps the true shikhar / dome / dhaja outline and ignores noisy lower facades. Returns uint8 alpha."""
    m = mask > 128
    h, w = m.shape
    has = m.any(axis=0)
    top = np.where(has, m.argmax(axis=0), h).astype(np.float32)
    if smooth > 1:  # remove 1–2 px speckle without rounding the spires
        k = np.ones(smooth) / smooth
        pad = np.pad(top, smooth // 2, mode="edge")
        top = np.minimum(top, np.convolve(pad, k, "valid")[:w] + 1)
    rows = np.arange(h, dtype=np.float32)[:, None]
    return ((rows >= top[None, :]) & has[None, :]).astype(np.uint8) * 255


def silhouette(mandir_id: str, view: str | None = None) -> Path:
    """Elegant, faithful silhouette of a real mandir (cached PNG, white on transparent):
    the massing — shikhars, domes, wings, mandovar — is traced from the official photo (only cleaned: thin poles,
    flags and speckle removed, edges smoothed), and every shikhar is then crowned with a drawn amalaka, kalash and
    dhaja at its measured apex, so the finials are crisp instead of photo noise. Positions, counts and heights stay
    the real building's. `view` = another verified photo of the mandir (e.g. "front")."""
    rec = get(mandir_id)
    cfg = json.dumps([rec.get("dhaja_on_every_shikhar"), (rec.get("views") or {}).get(view) if view else None,
                      rec.get("photo_url")], sort_keys=True)
    key = hashlib.sha1(cfg.encode()).hexdigest()[:8]  # config edits (dhaja, symmetric, background…) rebuild it
    out = DIR / f"{mandir_id}{'-' + view if view else ''}-silhouette-v{SILHOUETTE_VERSION}-{key}.png"
    src = photo(mandir_id, view)
    if out.exists() and out.stat().st_mtime >= src.stat().st_mtime:
        return out
    mask = _view_mask(mandir_id, view, src)
    t = trace(mask)
    if get(mandir_id).get("dhaja_on_every_shikhar"):  # verified against the photo (a pole can be missed)
        t["elements"] = [{**e, "dhaja": e["kind"] == "shikhar" or e["dhaja"]} for e in t["elements"]]
    rgba = render_silhouette(mask, t)
    rgba.save(out)
    return out


def _clean_massing(mask: np.ndarray, base: int) -> np.ndarray:
    """Building mask without poles/flags: vertical opening drops short flags, horizontal opening drops thin poles;
    then the roofline is filled solid to the base and its edge smoothed (shape preserved, jaggies removed)."""
    import cv2
    h, w = mask.shape
    m = (mask > 128).astype(np.uint8) * 255
    kv = max(5, int(h * 0.016)) | 1
    kh = max(5, int(w * 0.011)) | 1  # removes dhaja and kalash poles; drawn finials replace them
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((kv, 1), np.uint8))
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((1, kh), np.uint8))
    sky = skyline_from_mask(m, smooth=1)
    sky[base + 1:] = 0
    blur = cv2.GaussianBlur(sky.astype(np.float32), (0, 0), max(1.5, w * 0.0015))
    return (blur > 127).astype(np.uint8) * 255


def render_silhouette(mask: np.ndarray, t: dict, ss: int = 4) -> Image.Image:
    from PIL import ImageDraw, ImageFilter
    raw, x0, x1, base = _roofline(mask)
    body = _clean_massing(mask, base)
    top_px = int(base - t["height"] * 1.18)
    pad = int((x1 - x0) * 0.03)
    X0, Y0 = max(0, x0 - pad), max(0, top_px)
    crop = body[Y0:base + 1, X0:x1 + pad + 1]
    H, W = crop.shape
    crop = crop.copy()
    placed = []
    for e in t["elements"]:
        cx = e["x"] + x0 - X0
        half = max(3, int(e["w"] * 0.2))
        lo, hi = int(max(0, cx - half)), int(min(W - 1, cx + half))
        cols = crop[:, lo:hi + 1] > 0
        if not cols.any():
            continue
        apex = int(np.argmax(cols.any(axis=1)))
        if e["kind"] == "shikhar":
            # Centre on the tower body itself (its upper half), not on the photo's pole, which may stand off-axis.
            by = base - Y0
            r0, r1 = int(by - e["floor"] - 0.75 * (e["h"] - e["floor"])), int(by - e["floor"] - 0.45 * (e["h"] - e["floor"]))
            a0, a1 = int(max(0, cx - e["w"] / 2)), int(min(W, cx + e["w"] / 2 + 1))
            ys_, xs_ = np.nonzero(crop[max(0, r0):max(1, r1), a0:a1])
            if len(xs_):
                cx = a0 + float(xs_.mean())
            # The tower ends where it narrows to amalaka width; anything thinner above it is the photo's kalash /
            # pole remnant, replaced by the drawn finial.
            ic, need = int(round(cx)), 0.3 * e["w"]
            for y in range(apex, H):
                row = crop[y] > 0
                if not row[ic]:
                    continue
                l = r = ic
                while l > 0 and row[l - 1]:
                    l -= 1
                while r < W - 1 and row[r + 1]:
                    r += 1
                if r - l + 1 >= need:
                    span = int(e["w"] * 0.5)
                    crop[:y, max(0, ic - span):ic + span + 1] = 0  # remnant poles / kalash above the tower top
                    apex = y
                    break
        placed.append((e, cx, apex))
    big = Image.fromarray(crop).resize((W * ss, H * ss), Image.Resampling.BICUBIC).point(lambda v: 255 if v > 127 else 0)
    d = ImageDraw.Draw(big)
    for e, cx, apex in placed:
        if e["kind"] == "shikhar":
            _finial(d, cx * ss, apex * ss, e["w"] * ss, e.get("dhaja", False))
        else:  # domes carry a small kalash, no dhaja
            _finial(d, cx * ss, apex * ss, e["w"] * 0.55 * ss, False)
    a = big.filter(ImageFilter.GaussianBlur(ss * 0.45)).resize((W, H), Image.Resampling.LANCZOS)
    rgba = Image.new("RGBA", (W, H), (255, 255, 255, 0))
    rgba.putalpha(a)
    ys, xs = np.nonzero(np.asarray(a) > 8)
    return rgba.crop((int(xs.min()), int(ys.min()), int(xs.max()) + 1, H))


def _finial(d, cx: float, y: float, w: float, dhaja: bool) -> None:
    """Amalaka ring, kalash (pot with collar and bud) and — if the real shikhar carries one — a dhaja on a slim
    pole, flying right with a gentle swallow-tail. Proportions follow BAPS shikhar finials."""
    def ell(x, yy, rx, ry):
        d.ellipse((x - rx, yy - ry, x + rx, yy + ry), fill=255)
    am = w * 0.17
    ell(cx, y - am * 0.15, am, am * 0.34)                                  # amalaka
    ell(cx, y - am * 0.55, am * 0.55, am * 0.2)                            # second ring
    neck = y - am * 0.75
    d.rectangle((cx - w * 0.025, neck - w * 0.05, cx + w * 0.025, neck), fill=255)
    pot_r = w * 0.075
    pot_y = neck - w * 0.05 - pot_r * 0.85
    ell(cx, pot_y, pot_r, pot_r * 0.9)                                     # kalash body
    d.rectangle((cx - pot_r * 0.55, pot_y - pot_r * 1.25, cx + pot_r * 0.55, pot_y - pot_r * 0.75), fill=255)  # mouth
    bud_y = pot_y - pot_r * 1.25
    d.polygon([(cx - pot_r * 0.45, bud_y), (cx + pot_r * 0.45, bud_y), (cx, bud_y - pot_r * 1.4)], fill=255)  # bud
    if not dhaja:
        return
    pw = max(2.0, w * 0.018)
    pole_top = bud_y - w * 0.62
    d.rectangle((cx - pw / 2, pole_top, cx + pw / 2, bud_y), fill=255)
    ell(cx, pole_top, pw * 1.3, pw * 1.3)                                  # finial bead
    fw, fh = w * 0.42, w * 0.2
    x, yt = cx + pw / 2, pole_top + pw
    pts = []
    for i in range(17):                                                    # upper edge, slight wave
        u = i / 16
        pts.append((x + fw * u, yt + fh * 0.12 * u + np.sin(u * np.pi) * -fh * 0.08))
    pts.append((x + fw * 0.82, yt + fh * 0.55))                            # swallow-tail notch
    for i in range(16, -1, -1):                                            # lower edge, tapering
        u = i / 16
        pts.append((x + fw * u, yt + fh * (1 - 0.55 * u) + np.sin(u * np.pi) * fh * 0.06))
    d.polygon(pts, fill=255)


def list_all() -> list[dict]:
    return [{"id": k, "name": v["name"], "location": v["location"], "view": v["view"],
             "downloaded": (DIR / f"{k}.jpg").exists()} for k, v in registry().items()]


# ---------------------------------------------------------------- designed silhouette (faithful vector trace)

TRACE_VERSION = 3
SILHOUETTE_VERSION = 7  # bump when render_silhouette changes (cache key)


def _roofline(mask: np.ndarray) -> tuple[np.ndarray, int, int, int]:
    """Per-column building height above the base (px), plus x0, x1 and the base row."""
    m = mask > 128
    cover = m.sum(axis=1)
    rows = np.nonzero(cover > 0.35 * cover.max())[0]
    base = int(rows.max()) if len(rows) else m.shape[0] - 1
    has = m[:base + 1].any(axis=0)
    top = np.where(has, m[:base + 1].argmax(axis=0), base)
    xs = np.nonzero(has & (base - top > 0.04 * m.shape[0]))[0]
    x0, x1 = int(xs.min()), int(xs.max())
    return (base - top).astype(np.float32), x0, x1, base


def trace(mask: np.ndarray) -> dict:
    """Measure the real mandir's massing from its photo mask: shikhars (tall, pointed), domes (low, round), dhajas
    (thin spikes above a tower), the main roof (mandovar) level and the plinth. Units: px of the source photo, x
    relative to the building's left edge, heights above the base. These measurements place the drawn finials, so the
    designed silhouette follows the actual building (positions, counts, heights, widths)."""
    import cv2
    from scipy.ndimage import median_filter
    from scipy.signal import find_peaks
    raw, x0, x1, base = _roofline(mask)
    W = x1 - x0 + 1
    k = max(5, int(W * 0.012)) | 1
    # horizontal opening removes thin dhaja poles and flags (narrow enough to keep small domes); what survives is masonry (towers, domes, roof)
    opened = cv2.morphologyEx((mask > 128).astype(np.uint8) * 255, cv2.MORPH_OPEN, np.ones((1, k), np.uint8))
    om = opened[:base + 1] > 0
    solid = np.where(om.any(axis=0), base - om.argmax(axis=0), 0).astype(np.float32)
    body = median_filter(solid[x0:x1 + 1], size=max(3, k // 3) | 1)
    roof = float(np.percentile(body, 30))                    # main roof line (mandovar / parapet)
    tallest = float(body.max())
    # wall masses: grey opening wider than any tower removes shikhars and domes, leaving wings / mandovar steps
    from scipy.ndimage import grey_opening
    walls = np.minimum(grey_opening(body, size=max(5, int(W * 0.12))), roof * 1.08)
    peaks, props = find_peaks(body, prominence=max(5.0, (tallest - roof) * 0.025), distance=max(3, int(W * 0.03)))
    elements = []
    for i, p in enumerate(peaks):
        h = float(body[p])
        floor = float(walls[p])                              # the wall this tower / dome stands on
        rise = h - floor
        if rise < tallest * 0.025:
            continue
        lvl = floor + 0.35 * rise                            # width measured at 35 % of the rise
        lo = (peaks[i - 1] + p) // 2 if i else 0             # never wider than halfway to a neighbouring peak
        hi = (p + peaks[i + 1]) // 2 if i + 1 < len(peaks) else W - 1
        a = b = p
        while a > lo and body[a - 1] >= lvl:
            a -= 1
        while b < hi and body[b + 1] >= lvl:
            b += 1
        w = (b - a + 1) / 0.93                               # convex shikhar is 93 % of its base width there
        spike = raw[x0 + max(0, p - 2 * k):x0 + min(W, p + 2 * k + 1)].max() - h  # thin pole above = dhaja
        kind = "shikhar" if rise / max(w, 1) > 0.95 else "dome"
        elements.append({"kind": kind, "x": round(float(p), 1), "h": round(h, 1), "w": round(float(w), 1),
                         "floor": round(floor, 1), "dhaja": bool(spike > max(rise * 0.07, 6) and kind == "shikhar")})
    q = max(2.0, roof * 0.06)
    steps, start = [], 0
    for i in range(1, W + 1):
        if i == W or abs(walls[i] - walls[start]) > q:
            steps.append([start, i - 1, round(float(np.median(walls[start:i])), 1)])
            start = i
    merged = []
    for s in steps:  # fold slivers (< 4 % of the width) into their neighbour, then close any gaps
        if merged and (s[1] - s[0] < W * 0.04 or abs(s[2] - merged[-1][2]) < q):
            merged[-1][1] = s[1]
        else:
            merged.append(list(s))
    for i in range(1, len(merged)):
        merged[i - 1][1] = merged[i][0] - 1
    steps = merged or [[0, W - 1, roof]]
    return {"version": TRACE_VERSION, "width": W, "height": round(float(raw[x0:x1 + 1].max()), 1),
            "roof": round(roof, 1), "steps": steps, "elements": elements}
