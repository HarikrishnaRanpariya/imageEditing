"""Per-layout render context: geometry, motifs, lyrics, frames.

Each layout that needs computed values registers a handler with @layout_handler("<layout id>").
Add a layout = template + templates/layouts.json entry (+ a handler here only if it needs computed geometry).
"""
from __future__ import annotations

import html as htmllib

from PIL import Image

from bapsla import config
from bapsla.config import ROOT

FESTIVE_LAYOUTS = {"center/festival", "side/festival-message", "center/murti-singhasan", "side/murti"}


def _festival_ctx(spec: dict) -> dict:
    fid = spec.get("festival")
    ctx: dict = {}
    motifs = set(spec.get("motifs") or [])
    if fid and fid in config.festivals():
        motifs |= set(config.festivals()[fid].get("motifs", []))
    for m in ("toran", "diya", "moon", "morpankh", "petals"):
        ctx[f"motif_{m}"] = m in motifs
    return ctx


def _diyas_html(kind: str, layout_id: str = "") -> str:
    """Rows of diyas placed in empty space (never in front of a murti or guru photo)."""
    if layout_id == "center/festival":
        spots = [(820 + i * 150, 640) for i in range(7)]
    elif kind == "center":
        spots = [(140, 620), (2290, 620)]
    else:
        spots = [(110 + i * 150, 940) for i in range(6)]
    return "".join(f'<div class="diya" style="left:{x}px;top:{y}px;width:110px;height:110px"></div>' for x, y in spots)


def _petals_html(kind: str) -> str:
    spots = ([(700, 60, -10), (1800, 80, 20), (760, 640, 30), (1760, 650, -25), (1290, 20, 0)] if kind == "center"
             else [(60, 120, 10), (1000, 90, -20), (80, 960, 25), (1040, 980, -12)])
    return "".join(f'<div class="flower" style="left:{x}px;top:{y}px;transform:rotate({r}deg)"></div>'
                   for x, y, r in spots)


def _lyrics_html(stanzas: list[dict]) -> str:
    out = []
    for st in stanzas:
        lines = []
        for i, ln in enumerate(st["lines"]):
            mark = f'<span class="mk">{htmllib.escape(st["mark"])}</span>' if st["mark"] and i == len(st["lines"]) - 1 else ""
            lines.append(f'<div class="ln{" in" if ln.get("indent") else ""}">{htmllib.escape(ln["text"])}{mark}</div>')
        out.append(f'<div class="st">{"".join(lines)}</div>')
    return "".join(out)


def kirtan_record(spec: dict) -> dict | None:
    k = spec.get("kirtan")
    if not k:
        return None
    from bapsla import content
    if k.get("stanzas_gu"):
        return k
    return content.kirtan(int(k["part"]), int(k["number"]))


def _select_stanzas(stanzas: list[dict], sel) -> list[dict]:
    if isinstance(sel, list):
        return [stanzas[i] for i in sel if 0 <= i < len(stanzas)]
    total = sum(len(s["lines"]) for s in stanzas)
    if sel == "all" or (sel in (None, "auto") and total <= 10):
        return stanzas
    return stanzas[:2]  # tek + first stanza; the full kirtan goes on the live slides


def _layout_ctx(layout_id: str, ctx: dict, spec: dict, screen: dict, s_spec: dict) -> list[str]:
    """Geometry/text context specific to a layout. Returns warnings."""
    warnings: list[str] = []
    W, H = screen["width"], screen["height"]
    opts = s_spec.get("options") or {}
    layout = config.layouts()[layout_id]
    pct = spec.get("telecast_pct") if screen["kind"] == "center" else None
    if pct:
        if layout.get("telecast_safe"):
            ctx["telecast_pct"] = pct
            if spec.get("telecast_shape") == "center":
                ctx["telecast_class"] = "center-zone"
                ctx["telecast_style"] = f"width:{spec.get('telecast_width_pct', 46)}%"
        else:
            warnings.append(f"telecast requested but {layout_id} is not telecast-safe")
    tele_px = int(H * (ctx.get("telecast_pct") or 0) / 100)
    ctx.update(_festival_ctx(spec))
    ctx["toran_top"] = -18
    if ctx.get("motif_diya"):
        ctx["diyas_html"] = _diyas_html(screen["kind"], layout_id)
    if ctx.get("motif_petals"):
        ctx["petals_html"] = _petals_html(screen["kind"])
    handler = _HANDLERS.get(layout_id)
    ctx["layout_id"] = layout_id
    if handler:
        handler(ctx, spec, screen, s_spec, opts, W, H, tele_px, warnings)
    return warnings


_HANDLERS: dict = {}


def layout_handler(*layout_ids: str):
    """Register per-layout context (geometry, derived text) for one or more layout ids."""
    def deco(fn):
        for lid in layout_ids:
            _HANDLERS[lid] = fn
        return fn
    return deco


@layout_handler('center/kirtan')
def _ctx_center_kirtan(ctx: dict, spec: dict, screen: dict, s_spec: dict, opts: dict, W: int, H: int, tele_px: int,
                       warnings: list[str]) -> None:
    content_h = (H - tele_px - 10) if tele_px else H - 40
    ctx.update(content_h=content_h, arch_h=content_h - 30, arch_w=int((content_h - 30) * 0.7),
               waves_top=content_h // 2 - 110, plate_h=content_h + 160)
    ctx["right_x"] = W - 170 - ctx["arch_w"]


@layout_handler('center/pravachan')
def _ctx_center_pravachan(ctx: dict, spec: dict, screen: dict, s_spec: dict, opts: dict, W: int, H: int, tele_px: int,
                          warnings: list[str]) -> None:
    ctx["image_right"] = opts.get("image_side") == "right"
    ctx.update(title_en_px=72 if ctx.get("title_gu") else 120, title_en_h=170 if ctx.get("title_gu") else 300)
    if spec.get("telecast_shape") == "center":
        # Only the middle of the bottom is dark: the image keeps its full height; the title sits above the zone.
        ctx.update(img_h=H, content_h=H - tele_px - 20)
    else:
        ctx.update(img_h=(H - tele_px + 70) if tele_px else H, content_h=(H - tele_px - 70) if tele_px else H - 80)
    if spec.get("text_level", "detailed") != "minimal":
        ctx.setdefault("label", "PRAVACHAN")


@layout_handler('side/topic')
def _ctx_side_topic(ctx: dict, spec: dict, screen: dict, s_spec: dict, opts: dict, W: int, H: int, tele_px: int,
                    warnings: list[str]) -> None:
    ctx.update(title_en_px=62 if ctx.get("title_gu") else 110, title_en_h=160 if ctx.get("title_gu") else 420)
    if spec.get("text_level", "detailed") != "minimal":
        ctx.setdefault("label", "PRAVACHAN")
    pts = opts.get("points") or (s_spec.get("text") or {}).get("points")
    if pts:
        ctx["points_html"] = "<br>".join("◆ " + htmllib.escape(p) for p in pts)


@layout_handler('center/festival')
def _ctx_center_festival(ctx: dict, spec: dict, screen: dict, s_spec: dict, opts: dict, W: int, H: int, tele_px: int,
                         warnings: list[str]) -> None:
    top = 96 if ctx.get("motif_toran") else 50
    ctx.update(arch_y=top, arch_h=H - top - 40, col_top=110 if ctx.get("motif_toran") else 40)
    ctx["col_h"] = H - ctx["col_top"] - (150 if ctx.get("motif_diya") else 30)


@layout_handler('side/festival-message')
def _ctx_side_festival_message(ctx: dict, spec: dict, screen: dict, s_spec: dict, opts: dict, W: int, H: int, tele_px: int,
                               warnings: list[str]) -> None:
    ctx["col_h_side"] = 790 if ctx.get("motif_diya") else 880


@layout_handler('center/murti-singhasan')
def _ctx_center_murti_singhasan(ctx: dict, spec: dict, screen: dict, s_spec: dict, opts: dict, W: int, H: int, tele_px: int,
                                warnings: list[str]) -> None:
    ctx["side_w"] = 360


@layout_handler('side/murti')
def _ctx_side_murti(ctx: dict, spec: dict, screen: dict, s_spec: dict, opts: dict, W: int, H: int, tele_px: int,
                    warnings: list[str]) -> None:
    ctx.update(col_x=110, col_w=900, col_align="center", col_items="center", mandala_x=860, glow_left=960)


@layout_handler('center/background-art')
def _ctx_center_background_art(ctx: dict, spec: dict, screen: dict, s_spec: dict, opts: dict, W: int, H: int, tele_px: int,
                               warnings: list[str]) -> None:
    bg = config.backgrounds()[spec.get("background")]
    ctx["zone_style"] = bg.get("style", "glass")
    for side, key in (("left", "zl"), ("right", "zr")):
        z = bg.get("zones", {}).get(side)
        if not z:
            continue
        x, y, w, h = int(z[0] * W), int(z[1] * H), int(z[2] * W), int(z[3] * H)
        ctx.update({f"{key}_x": x, f"{key}_y": y, f"{key}_w": w, f"{key}_h": h, f"{key}_iw": w - 60})
    ctx["zone_left_on"] = bool((ctx.get("title_gu") or ctx.get("title")) and "zl_x" in ctx)
    ctx["zone_right_on"] = bool((ctx.get("subtitle") or ctx.get("date_text")) and "zr_x" in ctx)
    if (ctx.get("title_gu") or ctx.get("title")) and "zl_x" not in ctx:
        warnings.append(f"background {spec.get('background')} has no safe text zone; title omitted")


@layout_handler('side/background-panorama')
def _ctx_side_background_panorama(ctx: dict, spec: dict, screen: dict, s_spec: dict, opts: dict, W: int, H: int, tele_px: int,
                                  warnings: list[str]) -> None:
    bg = config.backgrounds()[spec.get("background")]
    with Image.open(ROOT / bg["file"]) as im:
        aw, ah = im.size
    band_h = int(W * ah / aw)
    has_top = bool(ctx.get("title_gu") or ctx.get("title"))
    has_bottom = bool(ctx.get("subtitle") or ctx.get("date_text"))
    if has_top and has_bottom:
        band_y = (H - band_h) // 2 + 20
    elif has_top:
        band_y = H - band_h - 80
    elif has_bottom:
        band_y = 80
    else:
        band_y = (H - band_h) // 2
    ctx.update(band_y=band_y, band_h=band_h, band_y_rule_top=band_y - 6, band_y_rule_bot=band_y + band_h,
               top_h=max(band_y - 70, 0), bot_h=max(H - band_y - band_h - 50, 0), has_top=has_top,
               has_bottom=has_bottom, art_src=(ROOT / bg["file"]).resolve().as_uri())


@layout_handler('center/art-windows', 'side/art-window')
def _ctx_center_art_windows(ctx: dict, spec: dict, screen: dict, s_spec: dict, opts: dict, W: int, H: int, tele_px: int,
                            warnings: list[str]) -> None:
    """Framed artwork with transparent windows. Each window gets a pre-composited plate (bapsla/plates.py):
    identical crown-to-feet height in every window, feet on the artwork's cloud line, no photo edges."""
    from bapsla import plates
    layout_id = ctx["layout_id"]
    art_id = spec.get("art") or "sinhasan-stars"
    bg = config.backgrounds()[art_id]
    ctx["art_src"] = (ROOT / bg["file"]).resolve().as_uri()
    geo = plates.window_geometry(ROOT / bg["file"], bg["windows"])
    murti_h = bg.get("murti_height_frac", 0.75) * min(g["window"][3] for g in geo.values())
    lift = bg.get("feet_above_ground", 26)
    cut = plates.floor_cut(ROOT / bg["file"], geo)
    ctx["art_src"] = cut.resolve().as_uri()
    for g in geo.values():
        g["art_file"] = str(cut)
    ctx["veil_src"] = plates.cloud_veil(ROOT / bg["file"], geo,
                                        {k: g["ground"] - lift for k, g in geo.items()}).resolve().as_uri()
    if layout_id == "center/art-windows":
        parts = []
        for slot, g in geo.items():
            x, y, w, h = g["box"]
            feet = g["ground"] - lift
            ctx[f"{slot}_plate"] = {"baseline_frac": (feet - y) / h, "crown_frac": (feet - murti_h - y) / h,
                                    "edge": g["edge"], "edge_rgb": g["edge_rgb"], "scale": 1.0,
                                    "art_file": g["art_file"], "art_box": g["box"]}
            parts.append(f'<div class="photo @@{slot}_class@@" data-slot="{slot}" style="left:{x}px;top:{y}px;'
                         f'width:{w}px;height:{h}px;">@@{slot}_html@@</div>')
        ctx["windows_html"] = "".join(parts)
        return
    cx, cy, cw, ch = bg["side_crop"]
    k = H / ch
    arch_w = round(cw * k)
    arch_x = W - arch_w - 150
    g = geo[bg.get("side_window", "left")]
    x, y, w, h = g["box"]
    feet = g["ground"] - lift
    ctx["hero_plate"] = {"baseline_frac": (feet - y) / h, "crown_frac": (feet - murti_h - y) / h,
                         "edge": g["edge"], "edge_rgb": g["edge_rgb"], "scale": k,
                         "art_file": g["art_file"], "art_box": g["box"]}
    ctx.update(arch_src=_side_crop(bg, art_id), arch_x=arch_x, arch_w=arch_w,
               ph_x=arch_x + round((x - cx) * k), ph_y=round((y - cy) * k), ph_w=round(w * k), ph_h=round(h * k),
               col_x=150, col_w=arch_x - 150 - 120, glow_left=arch_x + arch_w // 2 - 500,
               starfield_src=(ROOT / bg["starfield"]).resolve().as_uri(),
               clouds_src=(ROOT / bg["clouds"]).resolve().as_uri())


@layout_handler('center/festival-mosaic')
def _ctx_center_festival_mosaic(ctx: dict, spec: dict, screen: dict, s_spec: dict, opts: dict, W: int, H: int, tele_px: int,
                                warnings: list[str]) -> None:
    gap, top, hh = 16, 24, 720
    tc_w = 1040
    tc_x = (W - tc_w) // 2
    side_w = tc_x - 40 - gap
    big = round(side_w * 0.58)
    small = side_w - big - gap
    half = (hh - gap) // 2
    boxes = {"t1": (40, top, big, hh), "t2": (40 + big + gap, top, small, half),
             "t3": (40 + big + gap, top + half + gap, small, half),
             "t4": (tc_x + tc_w + gap, top, small, half), "t5": (tc_x + tc_w + gap, top + half + gap, small, half),
             "t6": (W - 40 - big, top, big, hh)}
    ctx["tiles_html"] = "".join(
        f'<div class="tile" style="left:{x}px;top:{y}px;width:{w}px;height:{h}px"><div class="photo @@{k}_class@@" '
        f'data-slot="{k}" style="left:0px;top:0px;width:{w}px;height:{h}px;">@@{k}_html@@</div></div>'
        for k, (x, y, w, h) in boxes.items())
    ctx.update(tc_x=tc_x, tc_w=tc_w, tc_iw=tc_w - 80)


@layout_handler('center/pro-brand', 'center/pro-split', 'side/pro-title', 'side/slide-background')
def _ctx_center_pro_brand(ctx: dict, spec: dict, screen: dict, s_spec: dict, opts: dict, W: int, H: int, tele_px: int,
                          warnings: list[str]) -> None:
    layout_id = ctx["layout_id"]
    b = config.brands().get(spec.get("brand") or "", {})
    has_logo = bool(ctx.get("logo_src"))
    if layout_id == "center/pro-brand":
        ctx.update(logo_w=960 if has_logo else 0, logo_y=310, rule_x=1150, rule_h=H - 300,
                   tcol_x=1230 if has_logo else 160, tcol_w=W - (1230 if has_logo else 160) - 110,
                   tcol_h=(H - tele_px - 90) if tele_px else H - 140, title_h=330)
        if not opts.get("hide_tagline"):
            ctx.setdefault("tagline", b.get("tagline", ""))
        if spec.get("text_level", "detailed") == "minimal" and not opts.get("show_tagline"):
            ctx["tagline"] = ""
    elif layout_id == "center/pro-split":
        ctx.update(tc_top=200 if has_logo else 60, tc_h=(H - (200 if has_logo else 60) - (tele_px or 60)))
    elif layout_id == "side/pro-title":
        has_photo = bool((s_spec.get("slots") or {}).get("photo"))
        ctx.update(has_photo=has_photo, col_w=980 if has_photo else 1660, logo_w=760 if has_logo else 0)
    else:
        v = opts.get("variant", "content")
        ctx.update(variant_title=v == "title", variant_content=v == "content")


@layout_handler('side/background-focus')
def _ctx_side_background_focus(ctx: dict, spec: dict, screen: dict, s_spec: dict, opts: dict, W: int, H: int, tele_px: int,
                               warnings: list[str]) -> None:
    pass


@layout_handler('side/lyrics')
def _ctx_side_lyrics(ctx: dict, spec: dict, screen: dict, s_spec: dict, opts: dict, W: int, H: int, tele_px: int,
                     warnings: list[str]) -> None:
    rec = kirtan_record(spec)
    if rec:
        ctx["lyrics_html"] = _lyrics_html(_select_stanzas(rec["stanzas_gu"], opts.get("stanzas")))
    ctx.update(lyrics_h=H - 250 - 120, lyrics_px=66, lyrics_max=80, lyrics_justify="center")


def _side_crop(bg: dict, bg_id: str) -> str:
    """One arch of a windowed artwork for side screens. Keeps the artwork's own clouds (so the plate join stays
    seamless), makes only its dark sky transparent (side screens have their own starfield), and feathers the crop's
    left/right edges so its clouds dissolve into the side screen's cloud bank."""
    out = config.CACHE / "derived" / f"{bg_id}-side-v2.png"
    src = ROOT / bg["file"]
    if not out.exists() or out.stat().st_mtime < src.stat().st_mtime:
        import numpy as np
        out.parent.mkdir(parents=True, exist_ok=True)
        x, y, w, h = bg["side_crop"]
        with Image.open(src) as im:
            crop = np.asarray(im.convert("RGBA").crop((x, y, x + w, y + h))).astype(np.float32)
        rgb = crop[..., :3]
        luma = rgb.mean(axis=2)
        sat = rgb.max(axis=2) - rgb.min(axis=2)
        rows = np.arange(h, dtype=np.float32)[:, None]
        sky = np.clip((70 - luma) / 40, 0, 1) * (sat < 40) * (rows < h * 0.80)
        alpha = crop[..., 3] * (1 - sky)
        xx = np.arange(w, dtype=np.float32)[None, :]
        fe = w * 0.12
        horiz = np.clip(np.minimum(xx, w - 1 - xx) / fe, 0, 1)
        cloud_zone = np.clip((rows - h * 0.74) / (h * 0.06), 0, 1)
        alpha = alpha * (horiz * cloud_zone + (1 - cloud_zone))
        crop[..., 3] = alpha
        Image.fromarray(crop.clip(0, 255).astype(np.uint8), "RGBA").save(out)
    return out.resolve().as_uri()

def _kirtan_ctx(ctx: dict, spec: dict) -> dict | None:
    rec = kirtan_record(spec)
    if not rec:
        return None
    ctx.setdefault("kirtan_title_gu", rec.get("title_gu", ""))
    ctx.setdefault("kirtan_poet_gu", rec.get("poet_gu", ""))
    if rec.get("source") == "kirtan":
        ctx.setdefault("kirtan_ref", f"anirdesh.com · Kirtan {rec['part']}.{rec['number']}")
    return {"ref": rec.get("ref"), "source": rec.get("source"), "url": rec.get("url"), "title_gu": rec.get("title_gu")}


def _frame_ctx(ctx: dict, slot: str, lslot: dict, screen: dict, opts: dict) -> None:
    if lslot.get("frame") != "singhasan":
        return
    from bapsla import ornaments
    bx, by, bw, bh = lslot["bay"]
    fr = ornaments.singhasan(bw, bh, f"{screen['position']}-{slot}")
    ox, oy, ow, oh = fr["opening"]
    ctx.update({f"{slot}_bx": bx, f"{slot}_by": by, f"{slot}_bw": bw, f"{slot}_bh": bh, f"{slot}_ox": ox,
                f"{slot}_oy": oy, f"{slot}_ow": ow, f"{slot}_oh": oh, f"{slot}_clip": fr["clip"],
                f"{slot}_frame_svg": fr["svg"]})


@layout_handler("center/cutout-duo")
def _ctx_cutout_duo(ctx: dict, spec: dict, screen: dict, s_spec: dict, opts: dict, W: int, H: int, tele_px: int,
                    warnings: list[str]) -> None:
    # Subjects stand on the floor; with a telecast band they stand on its top edge instead.
    bottom = H - (tele_px - 40 if tele_px else 0)
    ctx.update(cut_y=30, cut_h=bottom - 30, content_h=(H - tele_px - 40) if tele_px else H - 60)


@layout_handler("center/kirtan-stage")
def _ctx_kirtan_stage(ctx: dict, spec: dict, screen: dict, s_spec: dict, opts: dict, W: int, H: int, tele_px: int,
                      warnings: list[str]) -> None:
    ctx["content_h"] = H - 60 - (int(H * 0.30) if tele_px else 60)
    ctx["wave_top"] = 60 + ctx["content_h"] // 2 - 100
    ctx["waves"] = opts.get("waves", True)


@layout_handler("center/pravachan-stage", "side/topic-stage")
def _ctx_pravachan_stage(ctx: dict, spec: dict, screen: dict, s_spec: dict, opts: dict, W: int, H: int, tele_px: int,
                         warnings: list[str]) -> None:
    ctx["content_h"] = H - 96 - (int(H * 0.30) if tele_px else 60)  # title sits above the speaker's head line
    if opts.get("image_side") == "right":
        ctx["body_class"] = "mirror"
    pts = opts.get("points")
    if pts:
        ctx["points_html"] = "<br>".join(htmllib.escape(p) for p in pts)
