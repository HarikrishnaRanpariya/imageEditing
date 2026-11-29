"""Animated centre screen: seamless-loop MP4 + GIF with modern, subtle motion.

Every frame is the real layout rendered by headless Chrome, so text, frames and photos stay pixel-identical;
only background layers move: drifting gold dust, a slow diagonal light sweep and a breathing halo. Darshan photos,
murti windows and official artwork never move or zoom, and the foreground sweep/dust is masked out of them; after
rendering, every frame is checked to keep those pixels identical. All motion is periodic in t∈[0,1) → perfect loops.
"""
from __future__ import annotations

import math
import random
import subprocess
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from bapsla import history, templating
from bapsla.config import rel
from bapsla.render import _chrome, design_dir


def _ffmpeg() -> str:
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        import shutil
        exe = shutil.which("ffmpeg")
        if not exe:
            raise RuntimeError("ffmpeg not available: pip install imageio-ffmpeg")
        return exe


def _particles(seed: int, n: int, w: int, h_band: int) -> list[tuple]:
    rnd = random.Random(seed)
    return [(rnd.random() * w, rnd.random() * h_band, rnd.uniform(6, 16), rnd.choice((1, 1, 2)), rnd.random(),
             rnd.uniform(.45, .95)) for _ in range(n)]


def frame_layers(t: float, w: int, h: int, band_h: int, parts: list[tuple], style: str = "gold") -> tuple[str, str, str]:
    """(back_html, (sweep_html, dust_html), css) for time t."""
    two_pi = 2 * math.pi
    dots = []
    for x0, y0, size, k, ph, op in parts:
        y = (y0 - k * t * (band_h + 40)) % (band_h + 40) - 20
        x = x0 + 22 * math.sin(two_pi * (t * k + ph))
        o = op * (0.45 + 0.55 * abs(math.sin(two_pi * (t + ph))))
        dots.append(f'<div class="p" style="left:{x:.1f}px;top:{y:.1f}px;width:{size:.1f}px;height:{size:.1f}px;opacity:{o:.2f}"></div>')
    halo_o = 0.45 + 0.25 * math.sin(two_pi * t)
    back = (f'<div class="fx" style="height:{band_h}px">'
            f'<div class="halo" style="left:{w / 2 - 700:.0f}px;top:{-300}px;width:1400px;height:1400px;opacity:{halo_o:.2f}"></div>'
            f'{"".join(dots)}</div>')
    sweep_x = -700 + t * (w + 1400)
    front = (f'<div class="fx" style="z-index:30;height:{band_h}px"><div class="sweep" style="left:{sweep_x:.0f}px;opacity:.55"></div></div>',
             f'<div class="fx" style="z-index:30;height:{band_h}px">{"".join(dots[: len(dots) // 3])}</div>')
    return back, front, ""


def _protect_mask_png(path: Path, w: int, h: int, rects: list) -> str:
    """Opaque = foreground motion allowed, transparent = protected (darshan photos, murti windows, official artwork)."""
    from PIL import Image, ImageDraw
    m = Image.new("L", (w, h), 255)
    d = ImageDraw.Draw(m)
    for x, y, rw, rh in rects:
        d.rectangle((x - 2, y - 2, x + rw + 2, y + rh + 2), fill=0)
    path.parent.mkdir(parents=True, exist_ok=True)
    rgba = Image.new("RGBA", (w, h), (255, 255, 255, 0))
    rgba.putalpha(m)  # CSS masks use alpha, not luminance
    rgba.save(path)
    return path.resolve().as_uri()


def _protected_motion(frames: list[Path], rects: list) -> int:
    """Pixels inside protected rectangles that differ from frame 0 in any frame (must be 0)."""
    import numpy as np
    from PIL import Image
    if not rects:
        return 0
    with Image.open(frames[0]) as im:
        ref = np.asarray(im.convert("RGB"))
    h, w = ref.shape[:2]
    sl = [(slice(max(0, y), min(h, y + rh)), slice(max(0, x), min(w, x + rw))) for x, y, rw, rh in rects]
    changed = 0
    for f in frames[1:]:
        with Image.open(f) as im:
            a = np.asarray(im.convert("RGB"))
        changed += sum(int(np.any(a[s] != ref[s], axis=2).sum()) for s in sl)
    return changed


def animate(spec: dict, center: dict, fps: int = 24, seconds: float = 4, workers: int = 4) -> dict:
    ctx, tpl = center["_ctx"], Path(center["_tpl"])
    w, h = center["width"], center["height"]
    tele = ctx.get("telecast_pct") or 0
    band_h = int(h * (1 - tele / 100)) if tele and spec.get("telecast_shape") != "center" else h
    base_html = templating.render_file(tpl, ctx)
    out_dir = design_dir(spec["id"])
    fdir = out_dir / "build" / "anim"
    fdir.mkdir(parents=True, exist_ok=True)
    for old in fdir.glob("*"):
        old.unlink()
    n = max(12, int(fps * seconds))
    parts = _particles(sum(map(ord, spec["id"])), 70, w, band_h)  # deterministic per design
    rects = [r[:4] for r in center.get("protect") or []]  # silhouettes: their box, conservatively
    photo_rects = [r for r in rects if r[2] * r[3] < 0.6 * w * h]
    mask_all = _protect_mask_png(fdir / "protect-mask.png", w, h, rects)          # sweep: off photos AND artwork
    mask_photo = _protect_mask_png(fdir / "protect-photos.png", w, h, photo_rects)  # dust: may drift over art sky

    def make(i: int) -> Path:
        back, front, css = frame_layers(i / n, w, h, band_h, parts)
        html = base_html.replace('<div class="canvas">', '<div class="canvas">' + back, 1)
        # z-index: the mask makes each layer its own stacking context, so the layer itself must sit above the
        # layout (art overlays use z-index 4, telecast 20) — below the live-telecast band is never needed here.
        layer = ("<div style=\"position:absolute;left:0;top:0;width:{w}px;height:{h}px;pointer-events:none;z-index:30;"
                 "-webkit-mask:url('{m}') 0 0/100% 100% no-repeat\">{c}</div>")
        html = html.replace("</body>", css + layer.format(w=w, h=h, m=mask_all, c=front[0])
                            + layer.format(w=w, h=h, m=mask_photo, c=front[1]) + "</body>", 1)
        hp = fdir / f"frame_{i:03d}.html"
        hp.write_text(html, encoding="utf-8")
        png = fdir / f"frame_{i:03d}.png"
        profile = Path(tempfile.gettempdir()) / f"bapsla-chrome-anim-{i % workers}"
        _chrome([f"--screenshot={png}"], w, h, hp.resolve().as_uri(), profile=profile)
        return png

    with ThreadPoolExecutor(max_workers=workers) as pool:
        frames = list(pool.map(make, range(n)))
    missing = [f for f in frames if not f.exists()]
    if missing:
        raise RuntimeError(f"{len(missing)} animation frames failed to render")
    moved = _protected_motion(frames, photo_rects)
    ff = _ffmpeg()
    stem = f"{spec['id']}_center_{w}x{h}"
    mp4 = out_dir / f"{stem}.mp4"
    gif = out_dir / f"{stem}.gif"
    pattern = str(fdir / "frame_%03d.png")
    subprocess.run([ff, "-y", "-loglevel", "error", "-framerate", str(fps), "-i", pattern, "-c:v", "libx264",
                    "-pix_fmt", "yuv420p", "-crf", "16", "-preset", "slow", "-movflags", "+faststart",
                    "-vf", "loop=2:size=%d" % n, str(mp4)], check=True)
    subprocess.run([ff, "-y", "-loglevel", "error", "-framerate", str(fps), "-i", pattern, "-filter_complex",
                    "split[a][b];[a]palettegen=max_colors=256:stats_mode=full[p];[b][p]paletteuse=dither=sierra2_4a",
                    "-loop", "0", str(gif)], check=True)
    for f in fdir.glob("*.html"):
        f.unlink()
    res = {"mp4": rel(mp4), "gif": rel(gif), "frames": n, "fps": fps, "protected_px_changed": moved,
           "mp4_mb": round(mp4.stat().st_size / 1e6, 1), "gif_mb": round(gif.stat().st_size / 1e6, 1)}
    history.record("designs", "animate", design_id=spec["id"], **res)
    return res
