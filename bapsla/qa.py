"""Quality + devotional-guideline checks for a rendered screen set."""
from __future__ import annotations

from datetime import datetime, timedelta

from PIL import Image, ImageStat

from bapsla import config, history
from bapsla.config import ROOT

FOCUS = {"bhagwan-swaminarayan", "mahant-swami"}


def _c(level: str, check: str, msg: str, screen: str | None = None) -> dict:
    return {"level": level, "check": check, "screen": screen, "message": msg}


def _luma(png: str) -> float:
    with Image.open(ROOT / png) as im:
        small = im.convert("L")
        small.thumbnail((320, 320))
        return round(ImageStat.Stat(small).mean[0] / 255, 3)


def _hue(png: str) -> tuple[float, float] | None:
    """Saturation-weighted mean hue (degrees) and mean saturation of an image."""
    import colorsys
    import math
    with Image.open(ROOT / png) as im:
        small = im.convert("RGB")
        small.thumbnail((96, 96))
        sx = sy = st = 0.0
        n = 0
        for r, g, b in small.getdata():
            h, l, sat = colorsys.rgb_to_hls(r / 255, g / 255, b / 255)
            wgt = sat * (1 - abs(2 * l - 1))
            sx += math.cos(2 * math.pi * h) * wgt
            sy += math.sin(2 * math.pi * h) * wgt
            st += wgt
            n += 1
    if not n or st == 0:
        return None
    return (math.degrees(math.atan2(sy, sx)) % 360, st / n)


def _subjects(slot: dict) -> set[str]:
    subs = {t.split(":", 1)[1] for t in slot.get("tags") or [] if t.startswith("subject:")}
    if slot.get("parampara"):
        subs.add(slot["parampara"])
    return subs


def band_luma(png: str, bottom_pct: float, width_pct: float | None = None) -> float:
    """Mean luminance (0-1) of the bottom `bottom_pct`% of an image (only the central core when width_pct is set:
    the inner 50% width x bottom 55% height of the mid-centre zone where the speaker sits)."""
    with Image.open(ROOT / png) as im:
        g = im.convert("L")
        h, w = g.height, g.width
        if width_pct:
            zw = w * width_pct / 100 * 0.5
            band = g.crop((int(w / 2 - zw / 2), int(h * (1 - bottom_pct / 100 * 0.55)), int(w / 2 + zw / 2), h))
        else:
            band = g.crop((0, int(h * (1 - bottom_pct / 100)), w, h))
        band.thumbnail((640, 640))
        return round(ImageStat.Stat(band).mean[0] / 255, 3)


def _protected_unchanged(s: dict) -> list[dict]:
    """Devotional guard: finishing must not change a single pixel inside a protected rectangle (darshan photo,
    murti window, official artwork). Compares the finished master with its un-finished `.raw.png`."""
    png = ROOT / s["png"]
    raw = png.with_suffix(".raw.png")
    rects = [r for r in (s.get("protect") or []) if not (len(r) > 4 and r[4])]
    if not raw.exists() or not rects:
        return []
    import numpy as np
    with Image.open(png) as a, Image.open(raw) as b:
        fa, fb = np.asarray(a.convert("RGB")), np.asarray(b.convert("RGB"))
    if fa.shape != fb.shape:
        return [_c("warn", "protected", "finished and raw renders differ in size", s["position"])]
    h, w = fa.shape[:2]
    changed = total = 0
    for x, y, rw, rh in (r[:4] for r in rects):
        sl = (slice(max(0, y), min(h, y + rh)), slice(max(0, x), min(w, x + rw)))
        d = np.any(fa[sl] != fb[sl], axis=2)
        changed += int(d.sum()); total += d.size
    if changed:
        return [_c("fail", "protected", f"finishing changed {changed} of {total} protected darshan/artwork pixels",
                   s["position"])]
    return [_c("pass", "protected", f"{total} protected darshan/artwork pixels untouched by finishing", s["position"])]


def _shown_area(slot: dict) -> float:
    """Area the photo actually occupies on screen (contain/card fits draw smaller than their box)."""
    box = slot.get("box") or [0, 0]
    bw, bh = box[0], box[1]
    iw, ih = slot.get("width") or 0, slot.get("height") or 0
    if slot.get("fit") in ("contain", "card") and iw and ih:
        k = min(bw / iw, bh / ih)
        return iw * k * ih * k
    return bw * bh


def _murti_scale(s: dict) -> list[dict]:
    """Devotional rule: Thakorji (murti) is never shown smaller than a photo of the guru on the same screen."""
    slots = [v for v in s["slots"].values() if v.get("source") not in ("none", "missing", None)]
    murti = [_shown_area(v) for v in slots if v.get("role") == "thakorji"]
    guru = [_shown_area(v) for v in slots if v.get("role") == "guru"]
    if not murti or not guru or not all(murti + guru):
        return []
    if max(murti) < 0.97 * max(guru):
        return [_c("fail", "murti-scale", f"Thakorji is shown smaller ({max(murti):.0f} px²) than the guru photo "
                   f"({max(guru):.0f} px²) - enlarge the murti window or reduce the guru window", s["position"])]
    return [_c("pass", "murti-scale", "Thakorji shown at least as large as the guru photo", s["position"])]


def check(spec: dict, screens: list[dict], slides: list[dict] | None = None) -> dict:
    out: list[dict] = []
    category = spec.get("category", "sabha")
    focus_level = config.categories().get(category, {}).get("focus_level", "fail")
    lumas = {}
    for s in screens:
        pos = s["position"]
        with Image.open(ROOT / s["png"]) as im:
            if im.size != (s["width"], s["height"]):
                out.append(_c("fail", "dimensions", f"{im.size} != {(s['width'], s['height'])}", pos))
            else:
                out.append(_c("pass", "dimensions", f"{s['width']}x{s['height']}", pos))
        lumas[pos] = _luma(s["png"])
        out.extend(_protected_unchanged(s))
        if lumas[pos] < 0.06:
            out.append(_c("warn", "brightness", f"very dark ({lumas[pos]}) - may look muddy on LED", pos))
        elif lumas[pos] > 0.75:
            out.append(_c("warn", "brightness", f"very bright ({lumas[pos]}) - glare risk in a dim hall", pos))

        for w in s.get("warnings") or []:
            if "not telecast-safe" in w:
                out.append(_c("fail", "telecast", w + " - choose a telecast-safe layout", pos))
            if w.startswith("capture-size"):
                out.append(_c("warn", "capture", w, pos))
            if w.startswith("mandir view fallback"):
                out.append(_c("warn", "mandir-view", w + " - used the main photo; `scripts/bapsla mandir add-view`", pos))
        if s.get("telecast_pct"):
            centre = s.get("telecast_shape") == "center"
            lum = band_luma(s["png"], s["telecast_pct"], s.get("telecast_width_pct") if centre else None)
            lvl = "pass" if lum <= 0.07 else ("warn" if lum <= 0.12 else "fail")
            where = "mid-centre bottom zone" if centre else f"bottom {s['telecast_pct']}%"
            out.append(_c(lvl, "telecast", f"{where} luminance {lum} (needs <= 0.07 behind the speaker)", pos))

        for t in s.get("text_qa", []):
            if t["overflow"]:
                out.append(_c("fail", "text-overflow", "text does not fit its box even at minimum size - shorten it", pos))
            elif t["font_px"] < s["min_text_px"]:
                out.append(_c("warn", "text-size", f"text shrunk to {t['font_px']}px (< {s['min_text_px']}px readable minimum)", pos))

        for name, slot in s["slots"].items():
            src = slot.get("source")
            if src == "none":
                continue
            if src == "missing":
                out.append(_c("fail", "image-missing", f"slot '{name}' has no image - sync library or set media_id/file", pos))
                continue
            scale = slot.get("scale") or 0
            if src == "background" and scale > 1.3:
                out.append(_c("info", "resolution", f"artwork '{name}' scaled x{scale} (illustration, fine)", pos))
            elif scale > 2.0:
                out.append(_c("fail", "resolution", f"slot '{name}' upscaled x{scale} - will look blurry", pos))
            elif scale > 1.3:
                out.append(_c("info", "resolution", f"slot '{name}' enlarged x{scale} (Lanczos-resampled + sharpened)", pos))
            if src == "file" and not slot.get("authentic_source"):
                out.append(_c("warn", "authenticity", f"slot '{name}' uses an external file - confirm it is an authentic BAPS photo", pos))
            if slot.get("provenance") == "web-fallback":
                out.append(_c("warn", "provenance", f"slot '{name}' used the ~600 px web copy because the original could "
                              "not be downloaded - re-render online for the full-size original", pos))
            if slot.get("fit") == "cover" and s["layout"] == "side/darshan" and slot.get("faces"):
                # Would a face sit under the caption band (bottom 30%)?
                bw, bh = slot["box"]
                iw, ih = slot["width"], slot["height"]
                sc = max(bw / iw, bh / ih)
                off_y = (ih * sc - bh) * slot["object_position"][1] / 100
                for fx, fy, fw, fh in slot["faces"]:
                    cy = ((fy + fh / 2) * ih * sc - off_y) / bh
                    if cy > 0.70:
                        out.append(_c("warn", "face-under-text", f"a face in '{name}' may sit under the caption band", pos))
                        break

    center = [s for s in screens if s["position"] == "center"] or screens[:1]
    for s in screens:
        out.extend(_murti_scale(s))
    focus_hit = any(_subjects(slot) & FOCUS for s in center for slot in s["slots"].values())
    if spec.get("brand") and not focus_hit:
        focus_level = "info"
    out.append(_c("pass" if focus_hit else focus_level, "devotional-focus",
                  "Bhagwan Swaminarayan / Mahant Swami Maharaj featured on centre screen" if focus_hit else
                  "Centre screen must feature Bhagwan Swaminarayan and/or Mahant Swami Maharaj", "center"))

    by_pos = {s["position"]: s for s in screens}
    for s in screens:
        src = s.get("same_as")
        if src and src in by_pos:
            a_ids = sorted(str(v.get("media_id") or v.get("background") or v.get("path")) for v in by_pos[src]["slots"].values())
            b_ids = sorted(str(v.get("media_id") or v.get("background") or v.get("path")) for v in s["slots"].values())
            same = a_ids == b_ids and s["layout"] == by_pos[src]["layout"]
            out.append(_c("pass" if same else "fail", "side-mirror",
                          f"same content as {src}, layout mirrored" if same else f"content differs from {src}", s["position"]))
    hues = {s["position"]: _hue(s["png"]) for s in screens}
    centre_hue = next((hues[s["position"]] for s in screens if s.get("kind") == "center"), None)
    for pos, hs in hues.items():
        if centre_hue and pos != "center" and hs and centre_hue[1] > 0.2 and hs[1] > 0.2:
            diff = min(abs(hs[0] - centre_hue[0]), 360 - abs(hs[0] - centre_hue[0]))
            if diff > 70:
                out.append(_c("warn", "set-harmony", f"dominant hue {hs[0]:.0f}° vs centre {centre_hue[0]:.0f}° — "
                              "side and centre colour themes look unrelated", pos))

    if len(lumas) > 1 and max(lumas.values()) - min(lumas.values()) > 0.3:
        out.append(_c("warn", "set-balance", f"brightness differs a lot across screens {lumas}"))

    recent = {}
    cutoff = (datetime.now() - timedelta(days=30)).isoformat()
    for row in history.read("designs", limit=0, action="render"):
        if row.get("ts", "") < cutoff or row.get("design_id") == spec["id"] or row.get("draft"):
            continue
        for img in row.get("images") or []:
            if img.get("media_id"):
                recent[img["media_id"]] = row["design_id"]
    for s in screens:
        for name, slot in s["slots"].items():
            if "source:murti-darshan" in (slot.get("tags") or []):
                continue  # daily darshan is meant to be reused across a day's sets
            if slot.get("media_id") in recent:
                out.append(_c("warn", "reuse", f"slot '{name}' photo also used in {recent[slot['media_id']]} (last 30 days)",
                              s["position"]))

    for sl in slides or []:
        with Image.open(ROOT / sl["png"]) as im:
            if im.size != (sl["width"], sl["height"]):
                out.append(_c("fail", "dimensions", f"{im.size} != {(sl['width'], sl['height'])}", sl["position"]))
        for t in sl.get("text_qa", []):
            if t["overflow"]:
                out.append(_c("fail", "text-overflow", "slide text does not fit - split the stanza", sl["position"]))
            elif t["font_px"] < sl["min_text_px"]:
                out.append(_c("warn", "text-size", f"slide text {t['font_px']}px < {sl['min_text_px']}px", sl["position"]))
    if slides:
        out.append(_c("pass", "slides", f"{len(slides)} live slides rendered"))

    from bapsla import concept
    cs = concept.status(spec["id"])
    if cs["status"] == "ready":
        out.append(_c("pass", "concept", "design concept written (designs/<id>/concept.md)"))
    elif cs["status"] == "missing":  # designs from before the concept-first process
        out.append(_c("info", "concept", "no design concept yet - `scripts/bapsla design concept <id>` to start one"))
    else:
        out.append(_c("warn", "concept", f"design concept {cs['status']}"
                      + (f" ({cs['todos']} TODOs)" if cs["todos"] else "")
                      + " - write the thinking (colour meaning, motifs, idea, light) in designs/<id>/concept.md"))

    levels = [c["level"] for c in out]
    status = "fail" if "fail" in levels else ("warn" if "warn" in levels else "pass")  # "info" never blocks
    return {"status": status, "brightness": lumas, "checks": out}
