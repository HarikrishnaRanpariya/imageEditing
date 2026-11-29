"""Render event screen sets: spec.json -> HTML (per screen) -> PNG via headless Chrome -> QA -> history."""
from __future__ import annotations

import html as htmllib
import json
import re
from datetime import date, datetime
from pathlib import Path

import numpy as np
from PIL import Image

from bapsla import config, history, library, templating
from bapsla.config import ASSETS, DESIGNS, ROOT, TEMPLATES, rel

from bapsla.chrome import CHROME_CANDIDATES, _chrome, chrome_path, dump_dom, screenshot  # noqa: F401  (re-export)
from bapsla.layout_ctx import (_frame_ctx, _kirtan_ctx, _layout_ctx, _lyrics_html, kirtan_record)  # noqa: F401

layouts = config.layouts
brands = config.brands

_GEOM = re.compile(r'data-slot="(\w+)"[^>]*?style="left:(-?[\d.]+)px;top:(-?[\d.]+)px;width:([\d.]+)px;height:([\d.]+)px')
_PROTECT = re.compile(r'data-qa-protect="([^"]*)"')
_QA = re.compile(r'data-qa-font="(\d+)"\s+data-qa-overflow="(true|false)"')

def _object_position(img_w: int, img_h: int, box_w: float, box_h: float, focal: list[float],
                     head_room: float = 0.38) -> tuple[float, float]:
    """CSS object-position (%) that keeps the focal point (faces) well placed under object-fit: cover."""
    ia, ba = img_w / img_h, box_w / box_h
    fx, fy = focal
    px = py = 50.0
    if ia > ba:  # image wider: crop horizontally
        v = ba / ia
        left = min(max(fx - v / 2, 0), 1 - v)
        px = left / (1 - v) * 100 if v < 1 else 50
    else:        # image taller: crop vertically, keep faces at ~38% from the top
        v = ia / ba
        top = min(max(fy - v * head_room, 0), 1 - v)
        py = top / (1 - v) * 100 if v < 1 else 50
    return round(px, 2), round(py, 2)


def _scale_needed(img_w: int, img_h: int, box_w: float, box_h: float, fit: str) -> float:
    sx, sy = box_w / img_w, box_h / img_h
    return round(max(sx, sy) if fit == "cover" else min(sx, sy), 3)


def _portrait_file(parampara_id: str | None) -> Path | None:
    if not parampara_id:
        return None
    for ext in (".jpg", ".jpeg", ".png", ".webp"):
        p = ASSETS / "portraits" / f"{parampara_id}{ext}"
        if p.exists():
            return p
    return None


def resolve_background(name: str, bg_id: str | None) -> dict:
    bgs = config.backgrounds()
    if not bg_id or bg_id not in bgs:
        raise KeyError(f"slot {name}: unknown background '{bg_id}'. Known: {', '.join(bgs)}")
    bg = bgs[bg_id]
    path = ROOT / bg["file"]
    with Image.open(path) as im:
        w, h = im.size
    return {"slot": name, "role": "background", "source": "background", "background": bg_id, "path": str(path),
            "width": w, "height": h, "focal": [0.5, 0.5], "faces": [], "caption": bg.get("label", ""),
            "tags": [f"subject:{x}" for x in bg.get("subjects", [])], "authentic_source": True}


def draft_no_cut(spec_slot: dict) -> bool:
    return bool(spec_slot.get("media_id") or spec_slot.get("no_cutout") or spec_slot.get("cutout") == "blend")


def _cutout_ok(h: dict) -> bool:
    """Accept a candidate for a cutout slot only if its cutout passes the quality gate."""
    from bapsla import cutout
    if not cutout.available():
        return True
    path, _info = cutout.cutout_for(f"{h['media_id']}_web", ROOT / h["local_web"], h.get("faces"))
    return path is not None


def _blend_ok(h: dict, box: tuple, face_h: float | None = None, feather: float = 0.22, face_y: float = 0.36) -> bool:
    """Framing gate for photo-dissolve slots, using the exact placement of plates.blend_layout: the (largest) face
    must land inside the un-feathered zone of the visible photo, at a readable size, without heavy upscaling —
    no hands-only picks and never a fade through a face."""
    from bapsla import plates
    faces = h.get("faces") or []
    if not faces or not h.get("width"):
        return False
    bw, bh = box
    full_w = max(h["width"], h.get("full_width") or 0)
    lay = plates.blend_layout(h["width"], h["height"], faces, bw, bh, face_h=face_h, face_y=face_y)
    x0, y0, x1, y1 = lay["rect"]
    f0x, f0y, f1x, f1y = lay["face"]
    rw, rh = x1 - x0, y1 - y0
    inside = (f0x >= x0 + rw * (feather + 0.02) and f1x <= x1 - rw * (feather + 0.02)
              and f0y >= y0 + rh * feather * 0.4 + bh * 0.06 and f1y <= y0 + rh * 0.75)
    readable = (f1y - f0y) / bh >= 0.08 and rw >= bw * 0.55 and rh >= bh * 0.7
    sharp = lay["scale"] * h["width"] / full_w <= 2.2
    return inside and readable and sharp


def _search_ready(box_aspect: float, exclude: list[str], query: dict, pick: int = 0, accept=None) -> list[dict]:
    """Ranked search; photos that are only indexed (caption-only backfill) are downloaded + analysed on demand
    for the top candidates, then re-ranked with face/quality data. Offline: only local photos are used."""
    from bapsla import net
    n = 30 if accept else 12  # gated slots look deeper so the preferred scene survives the gate
    hits = library.search(target_aspect=box_aspect, exclude_ids=exclude, limit=n, **query)
    pending = [h for h in hits[:n - 2] if not h.get("local_web") or not h.get("analyzed_at")]
    if pending and not net.is_offline():
        for h in pending:
            try:
                library.ensure_local(h["media_id"])
            except Exception:
                continue
        hits = library.search(target_aspect=box_aspect, exclude_ids=exclude, limit=n, **query)

    def ok(h: dict) -> bool:
        if not h.get("local_web") or h.get("faces") is None and h.get("analyzed_at") is None:
            return False
        if query.get("orientation") and h.get("orientation") != query["orientation"]:
            return False
        if query.get("require_faces") and not h.get("faces"):
            return False
        return True
    good = [h for h in hits if ok(h)]
    if accept:  # lazy: gates can be costly (cutout gate runs the matting model), stop once `pick` is satisfied
        passed = []
        for h in good[:n]:
            if accept(h):
                passed.append(h)
                if len(passed) > pick:
                    break
        good = passed
    return good[min(pick, len(good) - 1):][:1] if good else []


def resolve_slot(name: str, spec_slot: dict, layout_slot: dict, box_aspect: float, used: list[str],
                 draft: bool, background_id: str | None = None, box: tuple | None = None) -> dict:
    """Pick (or honour) the image for a slot. Returns a resolved record used for HTML + QA + history."""
    spec_slot = spec_slot or {}
    parampara = spec_slot.get("parampara") or layout_slot.get("parampara")
    out = {"slot": name, "role": layout_slot.get("role"), "parampara": parampara}
    if layout_slot.get("role") == "background":
        return resolve_background(name, spec_slot.get("background") or background_id)
    if layout_slot.get("optional") and not spec_slot:
        out.update(source="none")
        return out
    mandir_id = spec_slot.get("mandir") or layout_slot.get("mandir")
    if mandir_id:
        # A real BAPS mandir (config/mandirs.json) — never an invented building.
        from bapsla import mandirs
        rec_m = mandirs.get(mandir_id)
        try:
            path = mandirs.photo(mandir_id)
        except Exception as e:  # offline / not yet fetched: show nothing rather than a wrong building
            out.update(source="missing", mandir=mandir_id, error=str(e))
            return out
        with Image.open(path) as im:
            w, h = im.size
        out.update(source="mandir", mandir=mandir_id, path=str(path), width=w, height=h,
                   focal=spec_slot.get("focal") or [0.5, 0.4], faces=[], caption=rec_m["name"],
                   page_url=rec_m["page_url"], tags=["subject:mandir"], authentic_source=True, provenance="official")
        return out
    file_ = spec_slot.get("file") or (None if spec_slot.get("media_id") else _portrait_file(parampara))
    if file_:
        path = (ROOT / file_) if not Path(file_).is_absolute() else Path(file_)
        from bapsla.analyze import analyze
        a = analyze(path)
        subj = layout_slot.get("parampara") or spec_slot.get("subject")
        out.update(source="file", path=str(path), width=a["width"], height=a["height"],
                   focal=spec_slot.get("focal") or a["focal"], faces=a["faces"], caption=spec_slot.get("caption", ""),
                   tags=[f"subject:{subj}"] if subj else [], authentic_source=str(path).startswith(str(ASSETS)))
        return out
    media_id = spec_slot.get("media_id")
    if not media_id:
        if spec_slot.get("replace") and spec_slot.get("query"):
            query = dict(spec_slot["query"])
        else:
            query = {**layout_slot.get("query", {}), **spec_slot.get("query", {})}
        fallback = spec_slot.get("fallback") or layout_slot.get("fallback")
        exclude = [] if query.get("latest") else used  # same-day darshan sets may repeat across screens
        mode = spec_slot.get("cutout", layout_slot.get("cutout"))
        accept = (_cutout_ok if mode is True and not draft_no_cut(spec_slot) else
                  (lambda h: _blend_ok(h, box or (box_aspect * 1000, 1000), face_h=layout_slot.get("face_h"),
                                       face_y=layout_slot.get("face_y", 0.36)))
                  if mode == "blend" else None)
        hits = _search_ready(box_aspect, exclude, query, pick=int(spec_slot.get("pick") or 0), accept=accept)
        if not hits and fallback:
            hits = _search_ready(box_aspect, used, fallback, accept=accept if mode == "blend" else None)
        if not hits:
            out.update(source="missing")
            return out
        media_id = hits[0]["media_id"]
    rec = library.get(media_id)
    if not rec:
        raise KeyError(f"slot {name}: media_id {media_id} not in library (run `bapsla library sync`)")
    if draft:
        path = ROOT / rec["local_web"]
        w, h = rec["width"], rec["height"]
        provenance = "draft-web"
    else:
        path = library.ensure_render_image(media_id)
        rec = library.get(media_id)
        with Image.open(path) as im:
            w, h = im.size
        single = not rec.get("full_url") or rec.get("full_url") == rec.get("web_url")
        provenance = ("single-size" if single else
                      "web-fallback" if media_id in library.FALLBACKS else "full")
    out.update(source="library", media_id=media_id, path=str(path), width=w, height=h, provenance=provenance,
               focal=spec_slot.get("focal") or rec.get("focal") or [0.5, 0.38], faces=rec.get("faces") or [],
               caption=rec.get("caption", ""), date=rec.get("date"), location=rec.get("location"),
               page_url=rec.get("page_url"), web_url=rec.get("web_url"), tags=rec.get("tags") or [],
               orientation=rec.get("orientation"), authentic_source=True)
    return out


PLATE_VERSION = 4  # bump when plates.window_plate changes (cache key)
RESAMPLE_VERSION = 3  # bump when the resampling recipe changes (part of every derivative's cache key)


def resample_for_box(path: Path, w: int, h: int, box_w: float, box_h: float, fit: str) -> Path:
    """Prepare a photo at the exact displayed size so Chrome never resamples it: Lanczos for enlargement
    (Photoshop 'Bicubic Smoother'-style + a light unsharp mask) and for reduction (Chrome's own downscale is
    softer and can alias jewellery/jali detail). Converted to sRGB, written lossless (PNG). Pure resampling — no AI,
    no change to the likeness. Cached by source identity + target size + recipe version."""
    import hashlib
    from bapsla.colour import save_png, to_srgb
    scale = _scale_needed(w, h, box_w, box_h, fit)
    if 0.98 <= scale <= 1.02:
        return path
    tw, th = max(1, round(w * scale)), max(1, round(h * scale))
    st = path.stat()
    key = hashlib.sha1(f"{path.resolve()}|{st.st_size}|{st.st_mtime_ns}|{RESAMPLE_VERSION}".encode()).hexdigest()[:10]
    out = config.CACHE / "resampled" / f"{path.stem}_{tw}x{th}_{key}.png"
    if not out.exists():
        from PIL import ImageFilter
        out.parent.mkdir(parents=True, exist_ok=True)
        with Image.open(path) as im:
            src = to_srgb(im, keep_alpha=True)  # transparent PNGs (portraits, cutouts) keep their alpha
        big = src.resize((tw, th), Image.Resampling.LANCZOS, reducing_gap=3.0 if scale < 1 else None)
        if scale > 1.05:
            big = big.filter(ImageFilter.UnsharpMask(radius=min(2.0, 0.8 * scale), percent=40, threshold=3))
        save_png(big, out, compress_level=3)
    return out


def _zoomed_html(res: dict, box_w: float, box_h: float, zoom: float) -> tuple[str, str, dict]:
    """Crop tighter than cover (Lightroom/Canva crop): enlarge by `zoom` and centre the focal point, clamped so
    the photo always fills the box. Pixels are only resampled, never altered."""
    w, h = res["width"], res["height"]
    scale = max(box_w / w, box_h / h) * zoom
    dw, dh = w * scale, h * scale
    fx, fy = res["focal"]
    left = min(max(box_w / 2 - fx * dw, box_w - dw), 0)
    top = min(max(box_h / 2 - fy * dh, box_h - dh), 0)
    src = resample_for_box(Path(res["path"]), w, h, box_w * zoom, box_h * zoom, "cover")
    html = (f'<img class="ph" src="{src.resolve().as_uri()}" style="left:{left:.0f}px;top:{top:.0f}px;'
            f'width:{dw:.0f}px;height:{dh:.0f}px">')
    return html, "", {"fit": "zoom", "zoom": zoom, "offset": [round(left), round(top)], "scale": round(scale, 3)}


def _apply_plate(res: dict, p: dict, bw: int, bh: int, draft: bool) -> None:
    """Pre-composite the photo into its frame window (consistent scale, ground line, sanctum environment)."""
    from bapsla import plates
    src = Path(res["path"])
    try:
        mask = plates.subject_mask(f"{res['media_id']}_{'web' if draft else 'full'}", src)
    except Exception as e:  # rembg unavailable: keep the plain photo
        res["plate_info"] = {"error": str(e)}
        return
    out = config.CACHE / "plates" / f"{res['media_id']}_{bw}x{bh}_{p['baseline_frac']:.3f}_{p['crown_frac']:.3f}_v{PLATE_VERSION}.png"
    region = None
    if p.get("art_file"):
        region = plates.art_region(Path(p["art_file"]), tuple(p["art_box"]), p.get("scale", 1.0))
        region = np.asarray(Image.fromarray(region).resize((bw, bh), Image.Resampling.LANCZOS))
    res["plate_info"] = plates.window_plate(src, mask, bw, bh, p["baseline_frac"], p["crown_frac"], out,
                                            edge=p.get("edge"), edge_rgb=p.get("edge_rgb"), edge_scale=p.get("scale", 1.0),
                                            art_region=region)
    res["plate_path"] = str(out)


def _apply_blend(res: dict, bw: int, bh: int, draft: bool, face_h: float | None = None, face_y: float = 0.36) -> None:
    """Feathered photo dissolve (plates.blend_plate) — the robust alternative to a hard cutout."""
    from bapsla import plates
    try:
        mask = plates.subject_mask(f"{res['media_id']}_{'web' if draft else 'full'}", Path(res["path"]))
    except Exception as e:
        res["blend_info"] = {"error": str(e)}
        return
    out = config.CACHE / "blends" / f"{res['media_id']}_{'web' if draft else 'full'}_{bw}x{bh}_{face_h or 0}_{face_y}.png"
    res["blend_info"] = plates.blend_plate(Path(res["path"]), mask, bw, bh, res.get("faces"), out, face_h=face_h,
                                           face_y=face_y)
    res["blend_path"] = str(out)


def _apply_cutout(res: dict, draft: bool) -> None:
    from bapsla import cutout
    if not cutout.available():
        res["cutout_info"] = {"issues": ["rembg not installed"]}
        return
    key = f"{res['media_id']}_{'web' if draft else 'full'}"
    path, info = cutout.cutout_for(key, Path(res["path"]), res.get("faces"))
    res["cutout_info"] = {k: info.get(k) for k in ("coverage", "fragments", "holes_filled", "appendages", "issues")}
    if path:
        with Image.open(path) as im:
            res["cutout_path"], res["cutout_size"] = str(path), im.size
        res["cutout_bbox"] = info.get("bbox_in_source")


def _cutout_at_head_size(res: dict, box_w: float, box_h: float) -> tuple[str, str, dict] | None:
    """Place a cutout so its head is `target_face_h` of the box high with the face centred at `target_face_y` —
    the same head size in every set of a pack (consistent scale), base anchored to the box bottom."""
    cw, ch = res["cutout_size"]
    bx, by = res["cutout_bbox"][:2]
    fx, fy, fw, fh = max(res["faces"], key=lambda f: f[2] * f[3])
    face_px = fh * res["height"]
    if face_px <= 0:
        return None
    s = min(res["target_face_h"] * box_h / face_px, box_w * 1.15 / cw, box_h * 1.3 / ch)
    w, h = cw * s, ch * s
    fcx, fcy = ((fx + fw / 2) * res["width"] - bx) * s, ((fy + fh / 2) * res["height"] - by) * s
    left = min(max(box_w / 2 - fcx, box_w - w - box_w * 0.05), box_w * 0.05) if w > box_w * 0.9 else box_w / 2 - fcx
    top = res.get("target_face_y", 0.32) * box_h - fcy
    if top + h < box_h:
        top = box_h - h  # never float: the faded base always reaches the floor
    uri = Path(res["cutout_path"]).resolve().as_uri()
    return (f'<img class="cut" data-mask="{Path(res["cutout_path"]).resolve()}" src="{uri}" '
            f'style="left:{left:.0f}px;top:{top:.0f}px;width:{w:.0f}px;height:{h:.0f}px;right:auto;bottom:auto;object-fit:fill">',
            "", {"fit": "cutout-head", "scale": round(s * res["width"] / max(res["width"], 1), 3)})


def _slot_html(res: dict, box_w: float, box_h: float, fit_pref: str | None,
               zoom: float | None = None) -> tuple[str, str, dict]:
    if res.get("source") == "none":
        return "", "", {"fit": "none", "scale": None}
    if res.get("source") == "missing":
        return ('<div style="position:absolute;inset:0;background:radial-gradient(circle,var(--bg3),var(--bg1))"></div>',
                "", {"fit": "none", "scale": None})
    if res.get("plate_path"):
        return (f'<img class="ph" src="{Path(res["plate_path"]).resolve().as_uri()}" style="object-fit:fill">', "",
                {"fit": "plate", "scale": res["plate_info"]["scale"], "plate": res["plate_info"]})
    if res.get("blend_path"):
        return (f'<img class="cut blend" data-mask="{Path(res["blend_path"]).resolve()}" '
                f'src="{Path(res["blend_path"]).resolve().as_uri()}">', "",
                {"fit": "blend", "scale": res["blend_info"]["scale"]})
    if res.get("cutout_path") and res.get("target_face_h") and res.get("faces") and res.get("cutout_bbox"):
        placed = _cutout_at_head_size(res, box_w, box_h)
        if placed:
            return placed
    if res.get("cutout_path"):
        cw, ch = res["cutout_size"]
        return (f'<img class="cut" data-mask="{Path(res["cutout_path"]).resolve()}" '
                f'src="{Path(res["cutout_path"]).resolve().as_uri()}">', "",
                {"fit": "cutout", "scale": round(min(box_w / cw, box_h / ch), 3)})
    if res.get("cutout_info"):
        # Quality gate rejected the cutout: soft-edged oval photo instead of a bad cut.
        uri = Path(res["path"]).resolve().as_uri()
        px, py = _object_position(res["width"], res["height"], box_w, box_h, res["focal"])
        # Quality gate rejected the cutout → an elegant portrait card (rounded, gold keyline, soft shadow) sized to
        # the photo's own aspect and bottom-centred in the slot, instead of a forced cut.
        ar = res["width"] / res["height"]
        cw = min(box_w * 0.86, box_h * 0.84 * ar)
        ch = cw / ar
        left, top = (box_w - cw) / 2, box_h - ch - box_h * 0.06
        return (f'<img class="ph" src="{uri}" style="left:{left:.0f}px;top:{top:.0f}px;width:{cw:.0f}px;height:{ch:.0f}px;'
                f'object-fit:cover;border-radius:22px;outline:3px solid color-mix(in srgb, var(--accent) 80%, transparent);'
                f'outline-offset:-3px;box-shadow:0 26px 60px rgba(0,0,0,.55)">', "",
                {"fit": "card", "scale": round(max(cw / res["width"], ch / res["height"]), 3)})
    ratio = (res["width"] / res["height"]) / (box_w / box_h)
    if zoom and zoom > 1:
        return _zoomed_html(res, box_w, box_h, zoom)
    fit = fit_pref or ("contain" if ratio < 0.55 or ratio > 2.2 else "cover")
    src = resample_for_box(Path(res["path"]), res["width"], res["height"], box_w, box_h, fit)
    uri = src.resolve().as_uri()
    px, py = _object_position(res["width"], res["height"], box_w, box_h, res["focal"])
    imgs = ""
    if fit == "contain":
        imgs += f'<img class="ph-bg" src="{uri}">'
        style = "object-position:50% 50%"
    else:
        style = f"object-position:{px}% {py}%"
    imgs += f'<img class="ph" src="{uri}" style="{style}">'
    return imgs, ("contain" if fit == "contain" else ""), {
        "fit": fit, "object_position": [px, py], "scale": _scale_needed(res["width"], res["height"], box_w, box_h, fit)}


# ---------------------------------------------------------------- context

def _palette(spec: dict) -> dict:
    theme = config.theme(spec.get("theme", "satsang"))
    name = spec.get("palette") or theme["default_palette"]
    if name.startswith("brand:") or (spec.get("brand") and not spec.get("palette")):
        bid = name.split(":", 1)[1] if name.startswith("brand:") else spec["brand"]
        return {"palette_name": f"brand:{bid}", **brands()[bid]["palette"]}
    pal = {k: v for k, v in theme["palettes"][name].items() if k != "label"}
    return {"palette_name": name, **pal}


def _base_ctx(spec: dict, screen: dict) -> dict:
    ev = spec.get("event", {})
    ctx = {
        **_palette(spec), "width": screen["width"], "height": screen["height"],
        "assets": ASSETS.resolve().as_uri(), "min_text": screen["min_text_px"], "label_px": max(30, screen["min_text_px"]),
        "glow_x": "50%",
        "title": ev.get("title", ""), "title_gu": ev.get("title_gu", ""), "subtitle": ev.get("subtitle", ""),
        "date_text": ev.get("date_text", ""), "vijayate": ev.get("vijayate", config.theme()["taglines"]["vijayate"]["gu"]),
        "jay": ev.get("jay", config.theme()["taglines"]["jay"]["gu"]),
        "tithi_gu": ev.get("tithi_gu", ""), "tithi_en": ev.get("tithi_en", ""),
        "significance_en": ev.get("significance_en", ""), "body_class": "",
    }
    if spec.get("text_level", "detailed") == "minimal":
        # Reusable, uncluttered screens: no generic taglines, no dates/captions unless explicitly asked for.
        ctx.update(jay="", vijayate="", significance_en="")
        if not ev.get("show_date"):
            ctx["date_text"] = ""
    if spec.get("brand"):
        b = brands()[spec["brand"]]
        for key, ck in (("logo", "logo_src"), ("icon", "icon_src")):
            if b.get(key):
                ctx[ck] = (ROOT / b[key]).resolve().as_uri()
        ctx["brand_mode"] = True
    return ctx


def _apply_text(ctx: dict, screen_spec: dict) -> None:
    for k, v in (screen_spec.get("text") or {}).items():
        if k == "schedule" and isinstance(v, list):
            ctx["schedule_html"] = "<br>".join(
                f"<b>{htmllib.escape(i.get('time', ''))}</b>{htmllib.escape(i.get('item', ''))}" for i in v)
        else:
            ctx[k] = v
    for k, v in (screen_spec.get("options") or {}).items():
        ctx[k] = v


def _quote_ctx(ctx: dict, q: dict | None) -> dict | None:
    if not q:
        return None
    from bapsla import content
    if q.get("text_gu") or q.get("text_en"):
        rec = {"ref": q.get("ref", ""), "text_gu": q.get("text_gu", ""), "text_en": q.get("text_en", ""),
               "source": q.get("source", "custom")}
    elif q.get("source") in ("vato", "swamini-vato"):
        rec = content.vato(int(q["prakaran"]), int(q["number"]))
    elif q.get("source") == "vachanamrut":
        rec = content.vachanamrut_quote(int(q["number"]), lang=q.get("lang", "en"), para_en=q.get("para_en"),
                                        para_gu=q.get("para_gu"))
    elif q.get("source") in ("diksha", "satsang-diksha"):
        rec = content.diksha(int(q["number"]))
        if q.get("show") == "sanskrit":
            rec = {**rec, "text_gu": "\n".join(rec["sanskrit_gu"])}
    else:
        raise ValueError(f"Unknown quote source {q}")
    ctx.setdefault("label", {"swamini-vato": "સ્વામીની વાત", "vachanamrut": "વચનામૃત",
                             "satsang-diksha": "સત્સંગદીક્ષા"}.get(rec.get("source"), ""))
    ctx["quote_gu"] = rec.get("text_gu", "")
    ctx["quote_en"] = rec.get("text_en", "")
    ctx["ref"] = rec.get("ref", "")
    return {"ref": rec.get("ref"), "source": rec.get("source"), "url": rec.get("url") or rec.get("url_en")}


def _geometry(html: str) -> dict:
    return {m.group(1): tuple(float(x) for x in m.groups()[1:]) for m in _GEOM.finditer(html)}


# ---------------------------------------------------------------- main entry points

def design_dir(design_id: str) -> Path:
    return DESIGNS / design_id


def load_spec(design_id: str) -> dict:
    return json.loads((design_dir(design_id) / "spec.json").read_text(encoding="utf-8"))


def save_spec(spec: dict) -> Path:
    d = design_dir(spec["id"])
    d.mkdir(parents=True, exist_ok=True)
    p = d / "spec.json"
    p.write_text(json.dumps(spec, ensure_ascii=False, indent=2), encoding="utf-8")
    return p


def _screen_slot_spec(spec: dict, s_spec: dict, slot: str) -> dict:
    ss = dict((s_spec.get("slots") or {}).get(slot) or {})
    if spec.get("mandir") and "query" in ss and "source:murti-darshan" in (ss["query"].get("tags") or []):
        ss["query"] = {**ss["query"], "tags": [*ss["query"]["tags"], f"mandir:{spec['mandir']}"]}
    return ss


def render_screen(spec: dict, screen: dict, used: list[str], draft: bool) -> dict:
    pos = screen["position"]
    s_spec = spec["screens"].get(pos, {})
    all_layouts = layouts()
    layout_id = s_spec.get("layout")
    if layout_id not in all_layouts:
        raise KeyError(f"{pos}: unknown layout '{layout_id}'. Known: {', '.join(all_layouts)}")
    layout = all_layouts[layout_id]
    if layout["kind"] != screen["kind"]:
        raise ValueError(f"{pos}: layout {layout_id} is for {layout['kind']} screens, not {screen['kind']}")
    opts = s_spec.get("options") or {}

    ctx = _base_ctx(spec, screen)
    ctx.update({"arch_x": 110, "arch_w": 640, "col_x": 860, "col_w": 930, "mandala_x": 900, "glow_left": -40})
    _apply_text(ctx, s_spec)
    if opts.get("mirror"):
        ctx["body_class"] = "mirror"
    mandir_id = opts.get("mandir")  # (spec["mandir"] means the murti-darshan source mandir — not this)
    if mandir_id:
        # Scenic layouts draw "the mandir": use the REAL one's silhouette (traced from its official photo) + its name.
        # Any failure (offline, optional deps, view photo not on this machine) falls back, never breaks the render.
        from bapsla import mandirs
        try:
            try:
                ctx["mandir_mask"] = mandirs.silhouette(mandir_id, opts.get("mandir_view")).resolve().as_uri()
            except Exception as e:
                if not opts.get("mandir_view"):
                    raise
                ctx["mandir_mask"] = mandirs.silhouette(mandir_id).resolve().as_uri()
                ctx.setdefault("_warnings", []).append(f"mandir view fallback: {e}")
            ctx["mandir_name"] = mandirs.get(mandir_id)["name"]
        except Exception as e:
            ctx.setdefault("_warnings", []).append(f"mandir view fallback: real mandir unavailable ({e}); "
                                                   "generic decorative skyline used, unnamed")
    quote_meta = _quote_ctx(ctx, s_spec.get("quote"))
    kirtan_meta = _kirtan_ctx(ctx, spec)
    warnings = _layout_ctx(layout_id, ctx, spec, screen, s_spec)
    for slot, lslot in layout["slots"].items():
        _frame_ctx(ctx, slot, lslot, screen, opts)

    tpl = TEMPLATES / layout["file"]
    geom = _geometry(templating.render_file(tpl, ctx))
    resolved: dict[str, dict] = {}
    for slot, lslot in layout["slots"].items():
        _x, _y, bw, bh = geom.get(slot, (0, 0, screen["width"], screen["height"]))
        resolved[slot] = resolve_slot(slot, _screen_slot_spec(spec, s_spec, slot), lslot, bw / bh, used, draft,
                                      background_id=spec.get("background"), box=(bw, bh))
        if resolved[slot].get("media_id"):
            used.append(resolved[slot]["media_id"])
        mode = (_screen_slot_spec(spec, s_spec, slot) or {}).get("cutout", lslot.get("cutout"))
        if mode is True and resolved[slot].get("source") == "library" and not s_spec.get("no_cutout"):
            _apply_cutout(resolved[slot], draft)

    # Orientation-driven variant (e.g. portrait darshan photo -> arch layout instead of a harsh crop)
    hero = resolved.get("hero")
    if hero and hero.get("width") and layout.get("variants") and not s_spec.get("lock_layout"):
        orient = "portrait" if hero["width"] / hero["height"] < 0.87 else (
            "square" if hero["width"] / hero["height"] < 1.15 else "landscape")
        if orient in layout["variants"]:
            layout_id = layout["variants"][orient]
            layout = all_layouts[layout_id]
            tpl = TEMPLATES / layout["file"]
    if layout_id == "side/darshan-portrait" and hero and hero.get("width"):
        aw = int(min(max(930 * hero["width"] / hero["height"], 560), 820))
        ctx.update({"arch_w": aw, "col_x": 110 + aw + 100, "col_w": screen["width"] - (110 + aw + 100) - 110,
                    "mandala_x": 110 + aw - 300, "glow_left": 110 + aw // 2 - 450, "hero_src": Path(hero["path"]).resolve().as_uri()})
    minimal = spec.get("text_level", "detailed") == "minimal"
    if layout_id == "side/art-window" and hero and hero.get("source") == "library":
        shrine = next((t.split(":", 1)[1] for t in hero.get("tags") or [] if t.startswith("shrine:")), None)
        mandir = next((t.split(":", 1)[1] for t in hero.get("tags") or [] if t.startswith("mandir:")), None)
        names = config.sources().get("murti_darshan", {}).get("mandirs", {}).get(mandir or "", {}).get("shrine_names", {})
        if shrine in names:
            ctx.setdefault("murti_gu", names[shrine]["gu"])
            ctx.setdefault("murti_en", names[shrine]["en"])
    if (layout_id in ("side/darshan", "side/darshan-portrait", "side/murti") and hero and hero.get("source") == "library"
            and not minimal):
        ctx.setdefault("caption", hero.get("caption", ""))
        if "meta" not in (s_spec.get("text") or {}):
            when = datetime.fromisoformat(hero["date"]).strftime("%d %b %Y") if hero.get("date") else ""
            loc = (hero.get("location") or "").split(",")[-1 if layout_id == "side/murti" else 0].strip()
            ctx["meta"] = " · ".join(x for x in (when, loc) if x)

    geom = _geometry(templating.render_file(tpl, ctx))
    slot_info = {}
    for slot, res in resolved.items():
        _x, _y, bw, bh = geom.get(slot, (0, 0, screen["width"], screen["height"]))
        fit_pref = ((s_spec.get("slots") or {}).get(slot) or {}).get("fit")
        zoom = ((s_spec.get("slots") or {}).get(slot) or {}).get("zoom")
        if ctx.get(f"{slot}_plate") and res.get("source") == "library":
            _apply_plate(res, ctx[f"{slot}_plate"], int(bw), int(bh), draft)
        mode = (_screen_slot_spec(spec, s_spec, slot) or {}).get("cutout", layout["slots"].get(slot, {}).get("cutout"))
        if layout["slots"].get(slot, {}).get("face_h"):
            res["target_face_h"] = layout["slots"][slot]["face_h"]
            res["target_face_y"] = layout["slots"][slot].get("face_y", 0.32)
        rejected = res.get("cutout_info") and not res.get("cutout_path")
        if res.get("source") == "library" and res.get("path") and not s_spec.get("no_cutout") and (
                mode == "blend" or rejected):
            ls = layout["slots"].get(slot, {})
            _apply_blend(res, int(bw), int(bh), draft, ls.get("face_h"), ls.get("face_y", 0.36))  # a rejected hard cut becomes a soft dissolve, never a bad cut
        img_html, cls, info = _slot_html(res, bw, bh, fit_pref, zoom)
        ctx[f"{slot}_html"] = img_html
        ctx[f"{slot}_class"] = cls
        if layout_id == "center/parampara" and res.get("parampara"):
            g = next((g for g in config.theme()["parampara"] if g["id"] == res["parampara"]), {})
            ctx[f"{slot}_name"] = g.get("label_gu", "")
        if layout_id == "center/festival-medallion" and slot == "medal":
            ctx["medal_class"] = (cls + " round").strip()
        for key in ("windows_html", "tiles_html"):
            if key in ctx:
                ctx[key] = ctx[key].replace(f"@@{slot}_class@@", ctx[f"{slot}_class"]).replace(f"@@{slot}_html@@", img_html)
        label = ((s_spec.get("slots") or {}).get(slot) or {}).get("label")
        if label:
            ctx[f"{slot}_label"] = label
        if res.get("source") == "mandir":
            ctx[f"{slot}_mandir_name"] = res.get("caption", "")  # a shown mandir is always named correctly
        slot_info[slot] = {**{k: v for k, v in res.items() if k != "path"}, "path": rel(res["path"]) if res.get("path") else None,
                           "box": [bw, bh], **info}

    out_dir = design_dir(spec["id"])
    png = out_dir / f"{spec['id']}_{pos}_{screen['width']}x{screen['height']}.png"
    text_qa, warn2, protect = _write_and_shoot(out_dir, pos, tpl, ctx, png, screen)
    look = s_spec.get("look") or spec.get("look")
    finish = None
    png.with_suffix(".raw.png").unlink(missing_ok=True)  # a stale raw from an earlier look would mislead QA
    if look and look != "none":
        from bapsla import finishing
        finish = finishing.apply_look(png, look, protect)
    return {"position": pos, "format": screen["format"], "layout": layout_id, "png": rel(png),
            "html": rel(out_dir / "build" / f"{pos}.html"), "kind": screen["kind"],
            "width": screen["width"], "height": screen["height"], "min_text_px": screen["min_text_px"],
            "slots": slot_info, "text_qa": text_qa, "quote": quote_meta, "kirtan": kirtan_meta,
            "telecast_pct": ctx.get("telecast_pct"), "telecast_shape": spec.get("telecast_shape", "band"),
            "telecast_width_pct": spec.get("telecast_width_pct", 46), "mirror": bool(opts.get("mirror")),
            "finish": finish, "protect": protect, "warnings": warnings + warn2 + ctx.get("_warnings", []), "_ctx": ctx, "_tpl": str(tpl)}


def _write_and_shoot(out_dir: Path, name: str, tpl: Path, ctx: dict, png: Path, screen: dict) -> tuple[list, list]:
    build = out_dir / "build"
    build.mkdir(parents=True, exist_ok=True)
    html_path = build / f"{name}.html"
    html_path.write_text(templating.render_file(tpl, ctx), encoding="utf-8")
    warnings = screenshot(html_path, png, screen["width"], screen["height"],
                          supersample=int(screen.get("supersample", 1)))
    dom = dump_dom(html_path, screen["width"], screen["height"])
    m = _PROTECT.search(dom)
    protect = json.loads(htmllib.unescape(m.group(1))) if m else []
    return [{"font_px": int(f), "overflow": o == "true"} for f, o in _QA.findall(dom)], warnings, protect


def render_slides(spec: dict) -> list[dict]:
    """Live slides (e.g. one kirtan stanza per slide) for the operator to advance during the sabha."""
    sl = spec.get("slides")
    rec = kirtan_record(spec)
    if not sl or not rec:
        return []
    fmt_id = sl.get("format", "side-1900x1080")
    screen = {**config.screens()[fmt_id], "format": fmt_id, "position": "slide"}
    layout = layouts()[sl.get("layout", "side/lyrics")]
    out_dir = design_dir(spec["id"])
    slides_dir = out_dir / "slides"
    slides_dir.mkdir(parents=True, exist_ok=True)
    for old in slides_dir.glob("*.png"):
        old.unlink()
    stanzas = rec["stanzas_gu"]
    outs = []
    for i, st in enumerate(stanzas, 1):
        ctx = _base_ctx(spec, screen)
        _kirtan_ctx(ctx, spec)
        ctx.update(lyrics_html=_lyrics_html([st]), lyrics_h=screen["height"] - 250 - 120, lyrics_px=84, lyrics_max=110, lyrics_justify="center",
                   slide_no=f"{i} / {len(stanzas)}")
        png = slides_dir / f"{spec['id']}_slide_{i:02d}.png"
        text_qa, warnings, _ = _write_and_shoot(out_dir, f"slide_{i:02d}", TEMPLATES / layout["file"], ctx, png, screen)
        outs.append({"position": f"slide-{i:02d}", "png": rel(png), "width": screen["width"], "height": screen["height"],
                     "min_text_px": screen["min_text_px"], "text_qa": text_qa, "warnings": warnings})
    return outs


def preview(design_id: str, screens_out: list[dict]) -> Path:
    """Hall view: all screens side by side in audience order on a dark stage."""
    scale, gap, pad = 0.33, 50, 60
    ims = [Image.open(ROOT / s["png"]).convert("RGB") for s in screens_out]
    ims = [im.resize((int(im.width * scale), int(im.height * scale)), Image.Resampling.LANCZOS) for im in ims]
    W = sum(i.width for i in ims) + gap * (len(ims) - 1) + pad * 2
    H = max(i.height for i in ims) + pad * 2
    canvas = Image.new("RGB", (W, H), (14, 12, 16))
    x = pad
    for im in ims:
        canvas.paste(im, (x, (H - im.height) // 2))
        x += im.width + gap
    out = design_dir(design_id) / "preview.png"
    from bapsla.colour import save_png
    save_png(canvas, out)
    return out


def _offline() -> bool:
    from bapsla import net
    return net.is_offline()


def _mirrored_spec(source_spec: dict, source_out: dict) -> dict:
    """Right screen = same content as the left screen, layout mirrored (photos/text never flipped)."""
    import copy
    sp = copy.deepcopy(source_spec)
    sp["layout"] = source_out["layout"]
    sp["lock_layout"] = True
    sp.setdefault("options", {})["mirror"] = True
    for slot, info in source_out["slots"].items():
        if info.get("media_id"):
            sp.setdefault("slots", {})[slot] = {**(sp.get("slots", {}).get(slot) or {}), "media_id": info["media_id"]}
        elif info.get("source") == "file" and info.get("path"):
            sp.setdefault("slots", {})[slot] = {**(sp.get("slots", {}).get(slot) or {}), "file": info["path"]}
    return sp


def _clean(out: dict) -> dict:
    return {k: v for k, v in out.items() if not k.startswith("_")}


def render_extras(spec: dict) -> list[dict]:
    """Additional single images that belong to the set (e.g. slide backgrounds for presenters' decks)."""
    outs = []
    for ex in spec.get("extras") or []:
        fmt_id = ex.get("format", "side-1900x1080")
        screen = {**config.screens()[fmt_id], "format": fmt_id, "position": ex["name"]}
        layout = layouts()[ex["layout"]]
        ctx = _base_ctx(spec, screen)
        _apply_text(ctx, ex)
        _layout_ctx(ex["layout"], ctx, spec, screen, ex)
        out_dir = design_dir(spec["id"])
        png = out_dir / "extras" / f"{spec['id']}_{ex['name']}_{screen['width']}x{screen['height']}.png"
        png.parent.mkdir(parents=True, exist_ok=True)
        text_qa, warnings, _ = _write_and_shoot(out_dir, f"extra_{ex['name']}", TEMPLATES / layout["file"], ctx, png, screen)
        outs.append({"position": ex["name"], "png": rel(png), "width": screen["width"], "height": screen["height"],
                     "min_text_px": screen["min_text_px"], "text_qa": text_qa, "warnings": warnings})
    return outs


def render(design_id: str, draft: bool = False, animate: bool | None = None) -> dict:
    from bapsla import qa
    spec = load_spec(design_id)
    venue_screens = config.venue_screens(spec.get("venue"))
    used: list[str] = list((spec.get("exclude_media_ids") or []))
    outs: list[dict] = []
    by_pos: dict[str, dict] = {}
    for s in venue_screens:
        pos = s["position"]
        s_spec = spec["screens"].get(pos)
        if s_spec is None:
            continue
        if s_spec.get("same_as"):
            src = s_spec["same_as"]
            if src not in by_pos:
                raise ValueError(f"{pos}: same_as '{src}' must be rendered before it (venue order)")
            local = {**spec, "screens": {**spec["screens"], pos: _mirrored_spec(spec["screens"][src], by_pos[src])}}
            out = render_screen(local, s, used, draft)
            out["same_as"] = src
        else:
            out = render_screen(spec, s, used, draft)
        by_pos[pos] = out
        outs.append(out)
    prev = preview(design_id, outs)
    slides = render_slides(spec)
    extras = render_extras(spec)
    animation = None
    if animate if animate is not None else spec.get("animate"):
        from bapsla import motion
        center = next((o for o in outs if o.get("kind") == "center"), None)
        if center:
            animation = motion.animate(spec, center, fps=spec.get("fps", 24), seconds=spec.get("loop_seconds", 4))
    report = qa.check(spec, outs, slides + extras)
    if animation and animation.get("protected_px_changed"):
        report["checks"].append({"level": "fail", "check": "motion-protected", "screen": "center",
                                 "message": f"animation moved {animation['protected_px_changed']} protected darshan px"})
        report["status"] = "fail"
    deliverables = {}
    if not draft:
        from bapsla import deliver
        deliver.clean(design_id)
        for o in outs:
            if spec.get("psd", True) and not o.get("same_as"):
                psd = deliver.write_psd(o, design_dir(design_id))
                if psd:
                    deliverables.setdefault("psd", []).append(rel(psd))
            deliverables.setdefault("profiles", []).extend(
                deliver.write_profiles(o, design_dir(design_id), spec.get("profiles", ["led", "projector", "stream"])))
    outs = [_clean(o) for o in outs]
    result = {"design_id": design_id, "draft": draft, "category": spec.get("category", "sabha"), "screens": outs,
              "slides": [s["png"] for s in slides], "extras": [e["png"] for e in extras], "animation": animation,
              "deliverables": deliverables,
              "preview": rel(prev), "qa": report, "rendered_at": datetime.now().isoformat(timespec="seconds")}
    (design_dir(design_id) / "render.json").write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    if not draft:
        for s in outs:
            for slot, info in s["slots"].items():
                if info.get("media_id"):
                    library.record_usage(info["media_id"], design_id, s["position"], slot)
    history.record("designs", "render", design_id=design_id, draft=draft, category=spec.get("category", "sabha"),
                   festival=spec.get("festival"), background=spec.get("background"), brand=spec.get("brand"),
                   slides=len(slides), extras=[e["png"] for e in extras], animation=animation,
                   offline=_offline(), title=spec.get("event", {}).get("title"),
                   palette=spec.get("palette"), outputs=[s["png"] for s in outs], preview=rel(prev),
                   qa_status=report["status"], qa_issues=[c for c in report["checks"] if c["level"] != "pass"],
                   images=[{"screen": s["position"], "slot": k, "media_id": v.get("media_id"), "source": v.get("source"),
                            "caption": v.get("caption"), "page_url": v.get("page_url")}
                           for s in outs for k, v in s["slots"].items()],
                   quotes=[s["quote"] for s in outs if s.get("quote")],
                   kirtan=next((s["kirtan"] for s in outs if s.get("kirtan")), None))
    return result


# ---------------------------------------------------------------- spec authoring

DEFAULT_LAYOUTS = {"darshan": "side/darshan", "backdrop": "center/darshan-trio", "message": "side/quote"}


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:48] or "event"


def new_spec(title: str, event_date: str | None = None, title_gu: str = "", subtitle: str = "",
             venue: str | None = None, palette: str | None = None, festival: str | None = None,
             layouts_override: dict | None = None, quote: dict | None = None, schedule: list | None = None,
             design_id: str | None = None) -> dict:
    theme = config.theme()
    d = date.fromisoformat(event_date) if event_date else date.today()
    if festival and not palette:
        palette = config.festivals().get(festival, {}).get("palette")
    spec = {
        "id": design_id or f"{d.isoformat()}-{slugify(title)}",
        "created": datetime.now().isoformat(timespec="seconds"),
        "venue": venue or config.venues()["default_venue"],
        "theme": "satsang",
        "palette": palette or theme["default_palette"],
        "festival": festival,
        "event": {"title": title, "title_gu": title_gu, "subtitle": subtitle,
                  "date": d.isoformat(), "date_text": d.strftime("%A, %d %B %Y")},
        "screens": {},
    }
    for s in config.venue_screens(spec["venue"]):
        layout = (layouts_override or {}).get(s["position"]) or DEFAULT_LAYOUTS.get(s["role"]) or (
            "center/darshan-trio" if s["kind"] == "center" else "side/darshan")
        entry: dict = {"layout": layout, "slots": {}}
        if festival:
            for slot in layouts()[layout]["slots"]:
                entry["slots"][slot] = {"query": {"festival": festival}} if s["kind"] == "side" else {}
        if layout == "side/quote":
            if not quote:
                try:
                    from bapsla import content
                    seed = int(d.strftime("%Y%m%d"))
                    v = content.pick_short_vato(seed)
                    quote = {"source": "vato", "prakaran": v["prakaran"], "number": v["number"]}
                except Exception:
                    quote = {"source": "vato", "prakaran": 1, "number": 2}
            entry["quote"] = quote
        if layout == "side/welcome":
            entry["text"] = {"title": title, "title_gu": title_gu, "subtitle": subtitle,
                             "meta": spec["event"]["date_text"]}
            if schedule:
                entry["text"]["schedule"] = schedule
        spec["screens"][s["position"]] = entry
    return spec
