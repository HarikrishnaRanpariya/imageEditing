"""Deliverables: layered PSD (Photoshop / Photopea / Affinity / GIMP), output profiles and the hand-off package.

PSD layers (bottom → top): "Design" = the layout re-rendered with every photo hidden (frames, text, ornaments);
"Photo N" = each photo region as its own positioned layer; "Final (finished)" = the finished composite —
hide it to edit underneath.
This gives designers a real starting point (swap a photo, re-grade a layer) in any PSD-capable editor.
"""
from __future__ import annotations

import json
import shutil
import zipfile
from datetime import datetime
from pathlib import Path

from PIL import Image

from bapsla import history, templating
from bapsla.chrome import screenshot
from bapsla.config import ROOT, rel
from bapsla.colour import save_png
from bapsla.finishing import PROFILES, apply_profile


def _design_only(screen: dict, out_dir: Path) -> Path:
    """Re-render the screen with every photo hidden (keeps frames, text, ornaments)."""
    ctx, tpl = screen["_ctx"], Path(screen["_tpl"])
    html = templating.render_file(tpl, ctx).replace(
        "</style>", ".photo img, .art-overlay { visibility: hidden !important; }</style>", 1)
    hp = out_dir / "build" / f"{screen['position']}.design.html"
    hp.write_text(html, encoding="utf-8")
    png = out_dir / "build" / f"{screen['position']}.design.png"
    screenshot(hp, png, screen["width"], screen["height"])
    return png


def write_psd(screen: dict, out_dir: Path) -> Path | None:
    try:
        from psd_tools import PSDImage
        from psd_tools.api.layers import PixelLayer
    except ImportError:
        return None
    w, h = screen["width"], screen["height"]
    psd = PSDImage.new("RGB", (w, h))
    design = Image.open(_design_only(screen, out_dir)).convert("RGB")
    psd.append(PixelLayer.frompil(design, psd, "Design (frames · text · ornaments)"))
    final = Image.open(ROOT / screen["png"]).convert("RGB")
    for slot, box in enumerate(screen.get("protect") or []):
        x, y, bw, bh = box[:4]
        x0, y0 = max(0, x), max(0, y)
        x1, y1 = min(w, x + bw), min(h, y + bh)
        if x1 - x0 < 8 or y1 - y0 < 8:
            continue
        crop = final.crop((x0, y0, x1, y1)).convert("RGBA")
        psd.append(PixelLayer.frompil(crop, psd, f"Photo {slot + 1}", top=y0, left=x0))
    psd.append(PixelLayer.frompil(final, psd, "Final (finished) — hide to edit layers below"))
    out = out_dir / "layered" / f"{Path(screen['png']).stem}.psd"
    out.parent.mkdir(parents=True, exist_ok=True)
    psd.save(out)
    return out


def write_profiles(screen: dict, out_dir: Path, profiles: list[str]) -> list[str]:
    outs = []
    src = Image.open(ROOT / screen["png"]).convert("RGB")
    for p in profiles:
        if p == "led":
            continue
        dest = out_dir / "profiles" / p / Path(screen["png"]).name
        dest.parent.mkdir(parents=True, exist_ok=True)
        save_png(apply_profile(src, p), dest)
        outs.append(rel(dest))
    return outs


def package(design_id: str) -> Path:
    """Zip everything an AV operator needs, with a manifest."""
    d = ROOT / "designs" / design_id
    res = json.loads((d / "render.json").read_text(encoding="utf-8"))
    out = d / f"{design_id}-package.zip"
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        for s in res["screens"]:
            z.write(ROOT / s["png"], f"screens/{Path(s['png']).name}")
        for key in ("slides", "extras"):
            for p in res.get(key) or []:
                z.write(ROOT / p, f"{key}/{Path(p).name}")
        for sub in ("layered", "profiles"):
            for f in sorted((d / sub).rglob("*")) if (d / sub).exists() else []:
                if f.is_file():
                    z.write(f, f"{sub}/{f.relative_to(d / sub)}")
        if res.get("animation"):
            z.write(ROOT / res["animation"]["mp4"], f"motion/{Path(res['animation']['mp4']).name}")
        z.write(ROOT / res["preview"], "preview.png")
        manifest = {"design_id": design_id, "packaged": datetime.now().isoformat(timespec="seconds"),
                    "screens": {s["position"]: {"file": Path(s["png"]).name, "size": f"{s['width']}x{s['height']}",
                                                "mirror_of": s.get("same_as")} for s in res["screens"]},
                    "profiles": {k: v["label"] for k, v in PROFILES.items()},
                    "notes": "LED = master files in screens/. Projector/stream variants in profiles/. "
                             "PSD files in layered/ open in Photoshop, Photopea (free, browser), Affinity or GIMP."}
        z.writestr("manifest.json", json.dumps(manifest, indent=2, ensure_ascii=False))
    history.record("designs", "package", design_id=design_id, file=rel(out), size_mb=round(out.stat().st_size / 1e6, 1))
    return out


def clean(design_id: str) -> None:
    d = ROOT / "designs" / design_id
    for sub in ("layered", "profiles"):
        shutil.rmtree(d / sub, ignore_errors=True)
