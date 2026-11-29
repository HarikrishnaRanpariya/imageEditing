"""Window plates: seamless integration of darshan photos into framed artwork (e.g. Sinhasan_Stars arches).

A plate is the photo pre-composited at the exact size of the frame's window, the way a retoucher would do it:

1. **Measure** the murti group with a subject mask (crown line, feet line, width). The mask is used only for
   measuring and as a *wide, soft* background mask — murti pixels are never cut, recoloured or retouched.
2. **Match scale**: every window gets the same crown-to-feet height (or width-limited for wide groups), so the
   three shrines read as one consistent scene.
3. **Ground plane**: the feet sit on the frame's cloud baseline; pedestals and printed captions fall below it,
   hidden by the artwork's clouds.
4. **One environment**: shrine walls / chandeliers far from the murtis recede into a shared sanctum darkness with
   a soft warm top light, and the plate fades to the sanctum colour at its sides — no rectangle edges anywhere.
"""
from __future__ import annotations

import os
from pathlib import Path

import numpy as np
from PIL import Image, ImageFilter

from bapsla import config

SANCTUM = np.array([10, 6, 10], np.float32)  # shared dark of every window (matches the night-sky artwork)


def subject_mask(key: str, src: Path) -> np.ndarray:
    """Raw subject mask (uint8), cached. Used only for measurement and soft background treatment."""
    out = config.CACHE / "masks" / f"{key}.png"
    if out.exists() and out.stat().st_mtime >= src.stat().st_mtime:
        return np.asarray(Image.open(out).convert("L"))
    os.environ.setdefault("U2NET_HOME", str(config.ASSETS / "models"))
    from rembg import remove, new_session  # optional dependency
    global _SESSION
    try:
        _SESSION
    except NameError:
        _SESSION = new_session("isnet-general-use")
    with Image.open(src) as im:
        m = remove(im.convert("RGB"), session=_SESSION, only_mask=True, post_process_mask=True).convert("L")
    out.parent.mkdir(parents=True, exist_ok=True)
    m.save(out)
    return np.asarray(m)


def _body(m: np.ndarray) -> np.ndarray:
    """The murtis' bodies: the mask opened (thin slivers such as a pillar edge or chandelier chain removed) with
    small islands dropped. Used to find the true crown line."""
    import cv2
    k = max(3, int(m.shape[1] * 0.025)) | 1
    body = cv2.morphologyEx(m, cv2.MORPH_OPEN, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    n, lab, stats, _ = cv2.connectedComponentsWithStats(body)
    if n > 1:
        big = stats[1:, cv2.CC_STAT_AREA].max()
        keep = [i for i in range(1, n) if stats[i, cv2.CC_STAT_AREA] >= big * 0.08]
        body = np.isin(lab, keep).astype(np.uint8) * 255
    return body


def measure(mask: np.ndarray) -> tuple[int, int, int, int]:
    """Robust subject bounds (x0, y0, x1, y1): rows/cols with >1% coverage, ignoring stray specks; the crown comes
    from the bodies so a sliver of shrine architecture above the murtis can't shrink the scale."""
    solid = mask > 128
    h, w = solid.shape
    body = _body(solid.astype(np.uint8) * 255) > 0
    top = np.where(body.any(axis=1))[0]
    if len(top):
        solid = solid.copy()
        solid[:top[0]] = False
    rows = np.where(solid.sum(axis=1) > w * 0.01)[0]
    if not len(rows):
        return 0, 0, w, h
    y0, y1 = int(rows[0]), int(rows[-1])
    band = solid[y0:y1 + 1]
    cols = np.where(band.sum(axis=0) > (y1 - y0) * 0.02)[0]
    x0, x1 = (int(cols[0]), int(cols[-1])) if len(cols) else (0, w)
    return x0, y0, x1, y1


def _soft_subject(mask: np.ndarray, grow: int, blur: int) -> np.ndarray:
    import cv2
    m = (mask > 96).astype(np.uint8) * 255
    # Fill holes (white vastra the model missed) so no part of a murti is ever darkened.
    ff = m.copy()
    cv2.floodFill(ff, np.zeros((m.shape[0] + 2, m.shape[1] + 2), np.uint8), (0, 0), 255)
    m = cv2.bitwise_or(m, cv2.bitwise_not(ff))
    # The hull covers every masked pixel at or below the murtis' crowns (so khes/drape tips are never darkened), but
    # nothing above them: slivers the model picks up (a pillar edge, a chandelier chain) would otherwise stretch the
    # hull over the shrine architecture.
    k = max(3, int(m.shape[1] * 0.025)) | 1
    rows = np.where(_body(m).any(axis=1))[0]
    if len(rows):
        m[:max(0, rows[0] - k)] = 0
    # Figure mask: the murtis themselves with gaps in fragmented drapes closed, kept at full brightness.
    kc = max(5, int(m.shape[1] * 0.05)) | 1
    fig = cv2.morphologyEx(m, cv2.MORPH_CLOSE, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (kc, kc)))
    fig = cv2.GaussianBlur(cv2.dilate(fig, np.ones((grow // 2 | 1, grow // 2 | 1), np.uint8)), (0, 0), blur / 2)
    pts = cv2.findNonZero(m)
    if pts is not None:
        m = np.zeros_like(m)
        cv2.fillConvexPoly(m, cv2.convexHull(pts), 255)
    m = cv2.dilate(m, np.ones((grow, grow), np.uint8))
    m = cv2.GaussianBlur(m, (0, 0), blur)
    return m.astype(np.float32) / 255, fig.astype(np.float32) / 255


def _fbm(h: int, w: int, seed: int, scales: tuple) -> np.ndarray:
    """Smooth fractal noise in [0, 1] (largest scale dominates) for cloud billows and texture."""
    rng = np.random.default_rng(seed)
    acc, tot = np.zeros((h, w), np.float32), 0.0
    for i, sc in enumerate(scales):
        sc = max(2, int(sc))
        n = rng.random((max(2, h // sc + 2), max(2, w // sc + 2))).astype(np.float32)
        up = np.asarray(Image.fromarray((n * 255).astype(np.uint8)).resize((w, h), Image.Resampling.BICUBIC),
                        np.float32) / 255
        amp = 0.55 ** i
        acc += up * amp
        tot += amp
    return acc / tot


def window_plate(src: Path, mask: np.ndarray, box_w: int, box_h: int, baseline_frac: float, crown_frac: float,
                 out: Path, max_width_frac: float = 0.9, edge: list | None = None, edge_rgb: list | None = None,
                 edge_scale: float = 1.0, art_region: np.ndarray | None = None) -> dict:
    """Composite `src` into a box_w×box_h plate. baseline_frac / crown_frac: target feet / crown lines as
    fractions of the box height (identical for every window → consistent scale)."""
    import cv2
    with Image.open(src) as im:
        img = im.convert("RGB")
    x0, y0, x1, y1 = measure(mask)
    target_h = (baseline_frac - crown_frac) * box_h
    k = min(target_h / max(1, y1 - y0), box_w * max_width_frac / max(1, x1 - x0))
    W, H = round(img.width * k), round(img.height * k)
    big = np.asarray(img.resize((W, H), Image.Resampling.LANCZOS), np.float32)
    soft, fig = _soft_subject(np.asarray(Image.fromarray(mask).resize((W, H), Image.Resampling.BILINEAR)),
                              grow=max(9, int(W * 0.035)) | 1, blur=max(6, int(W * 0.03)))
    # The shrine recedes like a spot-lit sanctum (gently darker, slightly muted) — never a muddy mask; murti untouched.
    luma = (big * np.array([0.299, 0.587, 0.114], np.float32)).sum(axis=2, keepdims=True)
    # Spot-lit sanctum: shrine walls, pillars and chandeliers fall into shadow with distance from the murti group
    # (its convex hull), so only the murtis and their immediate backdrop read — no busy shrine architecture.
    hull = (soft > 0.5).astype(np.uint8)
    dist = cv2.distanceTransform(1 - hull, cv2.DIST_L2, 5).astype(np.float32)
    fall = np.exp(-dist / max(8.0, box_w * 0.035))[..., None]
    bg = (luma + (big - luma) * 0.7) * (0.05 + 0.6 * fall)
    w = soft[..., None]
    # Inside the group hull the jali / pillar behind the murtis is dimmed to match the hull edge (0.65), while the
    # figures themselves (closed mask) keep every original pixel.
    inner = big * (0.62 + 0.38 * fig[..., None])
    comp = inner * w + bg * (1 - w)
    ox = round(box_w / 2 - (x0 + x1) / 2 * k)
    oy = round(baseline_frac * box_h - y1 * k)
    # Environment extension: where the photo doesn't reach, the window shows the same shrine, defocused and in
    # shadow (a cover-fit, heavily blurred copy of the receded background) — no black void, no rectangle edge.
    cover = max(box_w / W, box_h / H)
    cw_, ch_ = round(W * cover) + 2, round(H * cover) + 2
    env_img = cv2.resize(bg, (cw_, ch_), interpolation=cv2.INTER_AREA)
    ex0 = int(np.clip((ox + W / 2) * cover - box_w / 2 + (cw_ - W * cover) / 2, 0, cw_ - box_w))
    ey0 = int(np.clip(oy * cover + (ch_ - H * cover) / 2, 0, ch_ - box_h)) if ch_ > box_h else 0
    plate = env_img[ey0:ey0 + box_h, ex0:ex0 + box_w]
    plate = cv2.GaussianBlur(plate, (0, 0), box_w / 14) * 0.5
    sx0, sy0 = max(0, -ox), max(0, -oy)
    dx0, dy0 = max(0, ox), max(0, oy)
    cw, ch = min(W - sx0, box_w - dx0), min(H - sy0, box_h - dy0)
    if cw > 0 and ch > 0:
        region = comp[sy0:sy0 + ch, sx0:sx0 + cw]
        fe = max(12, int(box_w * 0.09))
        yy, xx = np.mgrid[0:ch, 0:cw].astype(np.float32)
        ex = np.minimum(xx + sx0, (W - 1) - (xx + sx0)) / fe
        ey = np.minimum(yy + sy0, (H - 1) - (yy + sy0)) / fe
        feather = np.clip(np.minimum(ex, ey), 0, 1)
        feather = (feather * feather * (3 - 2 * feather))[..., None]
        plate[dy0:dy0 + ch, dx0:dx0 + cw] = region * feather + plate[dy0:dy0 + ch, dx0:dx0 + cw] * (1 - feather)
    yy, xx = np.mgrid[0:box_h, 0:box_w].astype(np.float32)
    subj_full = np.zeros((box_h, box_w), np.float32)
    if cw > 0 and ch > 0:
        subj_full[dy0:dy0 + ch, dx0:dx0 + cw] = soft[sy0:sy0 + ch, sx0:sx0 + cw]
    env = (1 - subj_full)[..., None]
    # One light: warm top-centre pool on the environment; the reveal (inner sides of the arch) falls into shadow.
    d = np.sqrt(((xx - box_w / 2) / (box_w * 0.55)) ** 2 + ((yy - box_h * 0.3) / (box_h * 0.75)) ** 2)
    light = np.clip(1 - d, 0, 1)[..., None] ** 1.5
    plate = plate + light * np.array([34, 22, 10], np.float32) * env
    side = np.clip(np.minimum(xx, box_w - 1 - xx) / (box_w * 0.2), 0, 1)
    side = (side * side * (3 - 2 * side))[..., None]
    plate = plate * (1 - env * (1 - side) * 0.7)
    feet_y = oy + y1 * k
    # Floor: the shrine floor below the feet drops into shadow before the clouds take over.
    # Below the measured feet line there is no murti, so this ignores the (pedestal-inclusive) subject hull.
    fl = np.clip((yy - feet_y - box_h * 0.006) / (box_h * 0.05), 0, 1)
    plate = plate * (1 - 0.8 * (fl * fl * (3 - 2 * fl)))[..., None]
    if art_region is not None:
        # Ambient occlusion: the carved arch stands in front of the sanctum and shades it near its edges.
        A = art_region[..., 3].astype(np.float32) / 255
        arch = A * (yy < (baseline_frac * box_h))
        occl = cv2.GaussianBlur(np.roll(arch, (int(box_h * 0.012), 0), (0, 1)), (0, 0), box_w * 0.03)
        occl = np.clip(occl * 1.8, 0, 1)[..., None]
        plate = plate * (1 - 0.75 * occl * env)
    # Ground integration: volumetric cloud billows rise from the artwork's cloud edge and swallow the floor.
    if edge is not None:
        e = np.interp(np.arange(box_w), np.linspace(0, box_w - 1, len(edge)), np.array(edge, np.float32) * edge_scale)
        ec = np.stack([np.interp(np.arange(box_w), np.linspace(0, box_w - 1, len(edge_rgb)),
                                 np.array(edge_rgb, np.float32)[:, c]) for c in range(3)], 1)
    else:
        e = np.full(box_w, box_h * 0.95, np.float32)
        ec = np.tile(np.array([222, 224, 228], np.float32), (box_w, 1))
    seed = int(np.mean(e)) * 7 + box_w
    e = np.where(e < box_h * 0.6, np.median(e), e)
    e_s = np.convolve(np.pad(e, 30, mode="edge"), np.ones(61) / 61, "valid")
    span = box_h * 0.10
    bill = _fbm(1, box_w, seed, (box_w // 7, box_w // 14, box_w // 30))[0]
    bill = np.clip((bill - 0.35) / 0.4, 0, 1) ** 0.7  # rounded heads, flat troughs
    top = e_s - span * (0.15 + 0.45 * bill)  # just meets the artwork; the foreground veil makes the billows
    tex = _fbm(box_h, box_w, seed + 1, (40, 20, 9, 4))
    t = np.clip((yy - top[None, :] + (tex - 0.5) * span * 0.8) / (span * 0.75), 0, 1)
    mist = (t * t * (3 - 2 * t))[..., None]
    depth = np.clip((yy - top[None, :]) / (span * 1.6), 0, 1)[..., None]
    shade = (0.86 + 0.14 * (1 - depth)) * (0.93 + (tex[..., None] - 0.5) * 0.22)  # lit tops, soft texture
    target = np.clip(ec[None, :, :] * shade, 0, 255)
    near = np.clip((yy - (e_s[None, :] - span * 0.2)) / (span * 0.2), 0, 1)[..., None]
    target = target * (1 - near) + ec[None, :, :] * 0.97 * near  # exact cloud colour where the art turns opaque
    if art_region is not None:
        a = art_region[..., 3:4].astype(np.float32) / 255
        art = art_region[..., :3].astype(np.float32)
        solved = np.clip((target - a * art) / np.maximum(1 - a, 0.05), 0, 255)
        target = np.where(a > 0.02, solved, target)
    plate = plate * (1 - mist) + target * mist
    # Finish (environment only — the murtis keep every original pixel): an LED-safe black floor so the receded shrine
    # never crushes to pure 0, and grain matched to the photo's own noise so the synthetic environment isn't
    # tell-tale smoother than the photograph (it also dithers away banding on the LED wall).
    plate = np.maximum(plate, 7.0) * env + plate * (1 - env)
    photo = big[..., 1]
    sigma = float(np.clip(np.median(np.abs(photo - cv2.GaussianBlur(photo, (0, 0), 1.5))) * 1.48, 1.0, 4.0))
    noise = cv2.GaussianBlur(np.random.default_rng(seed + 2).normal(0, sigma, (box_h, box_w)).astype(np.float32),
                             (0, 0), 0.6)
    mid = 1 - np.abs(plate.mean(axis=2, keepdims=True) / 127.5 - 1)  # grain lives in the midtones
    plate = plate + noise[..., None] * (0.5 + 0.5 * mid) * env
    # Keep: every environment effect above (floor shadow, occlusion, mist, grain, black floor) is approximate around
    # the subject, so the murti's own pixels — its tight silhouette with holes filled (white vastra), from the crown
    # down to the feet line — are restored exactly from the resampled photo, with a 1–2 px inward anti-aliased edge.
    if cw > 0 and ch > 0:
        tight = (np.asarray(Image.fromarray(mask).resize((W, H), Image.Resampling.BILINEAR)) > 128).astype(np.uint8) * 255
        ff = cv2.copyMakeBorder(tight, 1, 1, 1, 1, cv2.BORDER_CONSTANT, value=0)  # fill always starts outside
        cv2.floodFill(ff, np.zeros((H + 4, W + 4), np.uint8), (0, 0), 255)
        tight = cv2.bitwise_or(tight, cv2.bitwise_not(ff[1:-1, 1:-1]))
        keep = cv2.GaussianBlur(cv2.erode(tight, np.ones((3, 3), np.uint8)), (0, 0), 1.0).astype(np.float32) / 255
        keep = np.where(tight > 0, np.maximum(keep, (cv2.erode(tight, np.ones((5, 5), np.uint8)) > 0) * 1.0), keep)
        kk = keep[sy0:sy0 + ch, sx0:sx0 + cw] * (yy[dy0:dy0 + ch, dx0:dx0 + cw] <= feet_y + 2)
        kk = kk[..., None]
        plate[dy0:dy0 + ch, dx0:dx0 + cw] = big[sy0:sy0 + ch, sx0:sx0 + cw] * kk + plate[dy0:dy0 + ch, dx0:dx0 + cw] * (1 - kk)
    out.parent.mkdir(parents=True, exist_ok=True)
    from bapsla.colour import save_png
    save_png(Image.fromarray(np.clip(plate + 0.5, 0, 255).astype(np.uint8)), out, compress_level=3)  # lossless
    return {"scale": round(k, 3), "subject_px": [round((x1 - x0) * k), round((y1 - y0) * k)],
            "crown_y": round(oy + y0 * k), "feet_y": round(oy + y1 * k)}


def window_geometry(art_file: Path, windows: dict, pad: tuple[int, int, int] = (6, 6, 130)) -> dict:
    """Per window: plate box (x, y, w, h) slightly larger than the transparent window, and the ground line
    (first fully opaque artwork row — the cloud top) measured from the artwork's alpha channel."""
    from functools import lru_cache

    @lru_cache(maxsize=8)
    def _rgba(path: str) -> np.ndarray:
        with Image.open(path) as im:
            return np.asarray(im.convert("RGBA"))

    rgba = _rgba(str(art_file))
    a = rgba[..., 3]
    side, top, bottom = pad
    out = {}
    for name, (x, y, w, h) in windows.items():
        cols = a[:, x + int(w * 0.3): x + int(w * 0.7)]
        ground = y + h
        for r in range(y + int(h * 0.5), a.shape[0]):
            if cols[r].mean() > 200:
                ground = r
                break
        bx, by, bw = x - side, y - top, w + 2 * side
        bh = min(h + top + bottom, a.shape[0] - by)
        # Per plate column: the row where the artwork's cloud becomes fully opaque (its hard edge) and the cloud
        # colour just below it. The plate must equal that colour at the edge for a seamless join.
        edge, edge_rgb = [], []
        for cx in range(bx, bx + bw):
            col = a[by + int(bh * 0.4):, min(max(cx, 0), a.shape[1] - 1)]
            hit = np.where(col >= 250)[0]
            r = by + int(bh * 0.4) + (int(hit[0]) if len(hit) else len(col) - 1)
            edge.append(r - by)
            cxx = min(max(cx, 0), a.shape[1] - 1)
            band = rgba[min(r + 4, a.shape[0] - 1):min(r + 40, a.shape[0]), cxx, :3].astype(float)
            edge_rgb.append((np.median(band, axis=0) * 0.96).tolist())  # the cloud body just below its top edge
        edge_arr = np.array(edge, np.float32)
        rgb_arr = np.array(edge_rgb, np.float32)
        # smooth the colour along the edge (keeps the join invisible, follows the cloud's light)
        kern = np.ones(15, np.float32) / 15
        rgb_arr = np.stack([np.convolve(np.pad(rgb_arr[:, c], 7, mode="edge"), kern, "valid") for c in range(3)], 1)
        out[name] = {"box": (bx, by, bw, bh), "ground": ground, "window": (x, y, w, h), "art_file": str(art_file),
                     "edge": edge_arr.tolist(), "edge_rgb": rgb_arr.tolist()}
    return out



def floor_cut(art_file: Path, geo: dict) -> Path:
    """Copy of a windowed artwork without the flat translucent mist sheet that some hand-cut artworks leave across
    each window floor (it reads as a pale slab under the murtis). Only that sheet's transparency changes, through a
    soft window mask (no seams by the pillars); the opaque cloud body and every art pixel stay as they are."""
    out = config.CACHE / "derived" / f"{art_file.stem}-floorcut-v1.png"
    if out.exists() and out.stat().st_mtime >= art_file.stat().st_mtime:
        return out
    import cv2
    with Image.open(art_file) as im:
        rgba = np.asarray(im.convert("RGBA")).copy()
    a = rgba[..., 3].astype(np.float32)
    cut = np.zeros_like(a)
    for g in geo.values():
        bx, by, bw, bh = g["box"]
        x, y, w, h = g["window"]
        interior = (a[y + int(h * 0.55), :] < 40).astype(np.float32)
        span = np.zeros_like(interior)
        span[max(0, bx):bx + bw] = 1
        interior = cv2.GaussianBlur((interior * span)[None, :], (0, 0), 10)[0]
        e = np.array(g["edge"], np.float32)
        e = np.where(e < bh * 0.6, np.median(e), e)
        for c in range(bw):
            cx = bx + c
            if not (0 <= cx < a.shape[1]) or interior[cx] < 0.01:
                continue
            r0, r1 = y + int(h * 0.5), by + int(e[c])
            col = a[r0:r1, cx]
            cut[r0:r1, cx] = np.maximum(cut[r0:r1, cx], interior[cx] * (col < 250))
    rgba[..., 3] = np.clip(a * (1 - cut), 0, 255).astype(np.uint8)
    out.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(rgba, "RGBA").save(out)
    return out


def cloud_veil(art_file: Path, geo: dict, feet: dict | None = None) -> Path:
    """Foreground cloud veil (RGBA, artwork size) laid over each window's cloud floor: billowed, textured cloud in
    the artwork's own cloud colour. It hides hand-cut flat ledges in the artwork's clouds (cloud over cloud — no
    seam) while staying below the murtis' feet (`feet`: window → feet line y). Artwork pixels are never altered."""
    feet = feet or {}
    tag = "-".join(str(round(feet.get(k, 0))) for k in geo)
    out = config.CACHE / "derived" / f"{art_file.stem}-veil-v4-{tag}.png"
    if out.exists() and out.stat().st_mtime >= art_file.stat().st_mtime:
        return out
    with Image.open(art_file) as im:
        aw, ah = im.size
    rgb = np.zeros((ah, aw, 3), np.float32)
    alpha = np.zeros((ah, aw), np.float32)
    ext = 60  # the veil runs past each window, in front of the pillar bases, so the floor cut is fully covered
    for i, (name, g) in enumerate(geo.items()):
        bx0, by, bw0, bh = g["box"]
        e = np.array(g["edge"], np.float32)
        e = np.where(e < bh * 0.6, np.median(e), e)
        e = np.pad(e, ext, mode="edge")
        e = np.convolve(np.pad(e, 20, mode="edge"), np.ones(41) / 41, "valid")
        bx, bw = bx0 - ext, bw0 + 2 * ext
        raw = np.array(g["edge"], np.float32)
        rgb0 = np.array(g["edge_rgb"], np.float32)
        cloud = np.median(rgb0[raw >= bh * 0.6], axis=0) if (raw >= bh * 0.6).any() else np.median(rgb0, axis=0)
        ec = np.tile(cloud, (bw, 1))  # one cloud colour — pillar columns would sample gold
        depth = bh * 0.085
        bill = np.clip((_fbm(1, bw, 211 + i, (bw // 6, bw // 12, bw // 26))[0] - 0.3) / 0.45, 0, 1) ** 0.8
        top = e - depth * (0.4 + 0.9 * bill)
        if name in feet:  # soft floor: billows may wrap the pedestal but never reach the feet
            lim = feet[name] - by + bh * 0.03
            top = lim + np.logaddexp(0, (top - lim) / 6) * 6
        y0, y1 = max(0, int(by + top.min() - 8)), min(ah, int(by + e.max() + depth * 1.4))
        tex = _fbm(y1 - y0, bw, 307 + i, (22, 10, 5))
        yy = np.arange(y0, y1, dtype=np.float32)[:, None] - by
        up = np.clip((yy - top[None, :] + (tex - 0.5) * depth * 0.6) / (depth * 0.5), 0, 1)
        down = 1 - np.clip((yy - e[None, :] - depth * 0.35) / (depth * 0.9), 0, 1)
        xx = np.arange(bw, dtype=np.float32)
        hf = np.clip(np.minimum(xx, bw - 1 - xx) / ext, 0, 1)
        a = (up * up * (3 - 2 * up)) * (down * down * (3 - 2 * down)) * (hf * hf * (3 - 2 * hf))[None, :]
        inside = np.clip((yy - top[None, :]) / (depth * 1.2), 0, 1)
        shade = (1.03 - 0.08 * inside) * (0.94 + (tex - 0.5) * 0.18)  # lit billow heads, soft texture
        col = np.clip(ec[None, :, :] * shade[..., None], 0, 255)
        xs = slice(max(0, bx), min(aw, bx + bw))
        cs = slice(xs.start - bx, xs.stop - bx)
        cur = alpha[y0:y1, xs]
        na = a[:, cs]
        rgb[y0:y1, xs] = np.where((na > cur)[..., None], col[:, cs], rgb[y0:y1, xs])
        alpha[y0:y1, xs] = np.maximum(cur, na)
    out.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(np.dstack([rgb, alpha * 255]).clip(0, 255).astype(np.uint8), "RGBA").save(out)
    return out


def art_region(art_file: Path, box: tuple, scale: float = 1.0) -> np.ndarray:
    """RGBA of the artwork under a plate box, resampled to the plate's pixel size (side screens scale the art)."""
    x, y, w, h = box
    with Image.open(art_file) as im:
        crop = im.convert("RGBA").crop((x, y, x + w, y + h))
    if scale != 1.0:
        crop = crop.resize((round(w * scale), round(h * scale)), Image.Resampling.LANCZOS)
    return np.asarray(crop)


def blend_layout(W: int, H: int, faces: list | None, box_w: int, box_h: int, face_h: float | None = None,
                 face_y: float = 0.36, max_face_h: float = 0.30) -> dict:
    """Where a photo sits inside a dissolve box: scale (cover-fit, or down to a target head size so paired subjects
    match), offset, and the visible rectangle (box ∩ photo). Shared by blend_plate and the renderer's framing gate."""
    cover = max(box_w / W, box_h / H)
    fx, fy, fw, fh = 0.45, 0.3, 0.1, 0.1  # no face: assume a centred subject
    if faces:
        fx, fy, fw, fh = max(faces, key=lambda f: f[2] * f[3])
    face_px = fh * H
    want = face_h if face_h else min(max_face_h, face_px * cover / box_h)
    s = min(cover, want * box_h / face_px) if face_px else cover
    pw, ph = W * s, H * s
    cx, cy = (fx + fw / 2) * pw, (fy + fh / 2) * ph
    ox, oy = box_w / 2 - cx, box_h * face_y - cy
    ox = min(max(ox, box_w - pw), 0) if pw >= box_w else max(0.0, min(ox, box_w - pw))
    # A photo shorter than the box may rise (its lower edge dissolves into the stage floor) but keeps ≥75% visible.
    oy = min(max(oy, box_h - ph), 0) if ph >= box_h else max(-0.25 * ph, min(oy, box_h - ph))
    rect = (max(0.0, ox), max(0.0, oy), min(box_w, ox + pw), min(box_h, oy + ph))
    face = (ox + fx * pw, oy + fy * ph, ox + (fx + fw) * pw, oy + (fy + fh) * ph)
    return {"scale": s, "offset": (ox, oy), "rect": rect, "face": face}


def blend_plate(src: Path, mask: np.ndarray, box_w: int, box_h: int, faces: list | None, out: Path,
                ambience: float = 0.10, face_y: float = 0.36, feather: float = 0.22,
                face_h: float | None = None) -> dict:
    """Broadcast-style photo dissolve: the photo keeps every pixel of the subject, its surroundings recede (darker,
    mostly transparent) and every edge melts into the stage. The subject mask is grown and blurred, so an
    imperfect mask (chairs, props) never produces a hard cut-out edge. face_h (fraction of box height) scales the
    photo to a target head size so paired subjects stay balanced. Returns an RGBA PNG of exactly box size."""
    import cv2
    with Image.open(src) as im:
        rgb = im.convert("RGB")
    W, H = rgb.size
    lay = blend_layout(W, H, faces, box_w, box_h, face_h=face_h, face_y=face_y)
    s, (ox, oy) = lay["scale"], lay["offset"]
    crop = (-ox / s, -oy / s, (box_w - ox) / s, (box_h - oy) / s)  # box in source pixels (may exceed the photo)
    canvas = Image.new("RGB", (box_w, box_h))
    x0, y0, x1, y1 = (int(round(v)) for v in lay["rect"])
    src_box = (max(0.0, (x0 - ox) / s), max(0.0, (y0 - oy) / s), min(W, (x1 - ox) / s), min(H, (y1 - oy) / s))
    canvas.paste(rgb.resize((x1 - x0, y1 - y0), Image.Resampling.LANCZOS, box=src_box), (x0, y0))
    photo = canvas
    if s > 1.05:
        photo = photo.filter(ImageFilter.UnsharpMask(radius=1.2, percent=60, threshold=2))
    mfull = Image.fromarray(mask).resize((W, H))
    mc = Image.new("L", (box_w, box_h))
    mc.paste(mfull.resize((x1 - x0, y1 - y0), Image.Resampling.BILINEAR, box=src_box), (x0, y0))
    m = (np.asarray(mc) > 96).astype(np.uint8) * 255
    ff = m.copy()
    cv2.floodFill(ff, np.zeros((box_h + 2, box_w + 2), np.uint8), (0, 0), 255)
    m = cv2.bitwise_or(m, cv2.bitwise_not(ff))
    grow = max(3, int(min(box_w, box_h) * 0.012))
    m = cv2.dilate(m, np.ones((grow, grow), np.uint8))
    soft = cv2.GaussianBlur(m, (0, 0), max(2.0, min(box_w, box_h) * 0.02)).astype(np.float32) / 255
    soft = soft ** 1.4  # quick fall-off: no pale halo of wall around the subject
    ys, xs = np.mgrid[0:box_h, 0:box_w].astype(np.float32)
    rw, rh = max(1, x1 - x0), max(1, y1 - y0)
    fw, fh = rw * feather, rh * feather * 0.65
    vign = (np.clip((xs - x0) / fw, 0, 1) * np.clip((x1 - 1 - xs) / fw, 0, 1) * np.clip((ys - y0) / (fh * 0.6), 0, 1)
            * np.clip((y1 - 1 - ys) / (fh * 0.8), 0, 1))
    vign = vign * vign * (3 - 2 * vign)  # smoothstep: no visible ramp ends
    arr = np.asarray(photo, np.float32)
    lum = cv2.GaussianBlur(arr.mean(axis=2) / 255, (0, 0), 6)
    amb = ambience * (1 - 0.75 * lum)  # bright walls vanish
    alpha = vign * (amb + (1 - amb) * soft)
    arr *= (0.3 + 0.7 * soft)[..., None]  # surroundings recede; subject untouched where soft≈1
    rgba = np.dstack([np.clip(arr, 0, 255), alpha * 255]).astype(np.uint8)
    out.parent.mkdir(parents=True, exist_ok=True)
    Image.fromarray(rgba, "RGBA").save(out)
    return {"scale": round(s, 3), "crop": [round(c) for c in crop], "ambience": ambience, "face_h": face_h}
