"""Colour management: one documented working space (sRGB) from source photo to delivered master.

- `to_srgb(im)`  converts a photo with an embedded ICC profile (Adobe RGB, Display P3, camera profiles…) into sRGB
  with a perceptual, non-creative transform. Untagged images are assumed to be sRGB (the web default).
- `save_png(im, path)`  writes a lossless PNG tagged with the sRGB ICC profile, so players, Photoshop and Canva
  interpret the pixels identically.
"""
from __future__ import annotations

import io
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageCms


@lru_cache(maxsize=1)
def srgb_icc() -> bytes:
    return ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()


def _is_srgb(icc: bytes) -> bool:
    try:
        desc = ImageCms.getProfileDescription(ImageCms.ImageCmsProfile(io.BytesIO(icc))) or ""
    except (OSError, ImageCms.PyCMSError):
        return True  # unreadable profile: treat as sRGB rather than guess
    return "srgb" in desc.lower().replace(" ", "")


def to_srgb(im: Image.Image, keep_alpha: bool = False) -> Image.Image:
    """RGB (RGBA with keep_alpha, when the image has transparency) in sRGB. A colour-space conversion only."""
    alpha = None
    if keep_alpha and (im.mode in ("RGBA", "LA", "PA") or "transparency" in im.info):
        alpha = im.convert("RGBA").getchannel("A")
    icc = im.info.get("icc_profile")
    rgb = im.convert("RGB") if im.mode != "RGB" else im.copy()
    if icc and not _is_srgb(icc):
        try:
            src = ImageCms.ImageCmsProfile(io.BytesIO(icc))
            dst = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB"))
            rgb = ImageCms.profileToProfile(rgb, src, dst, renderingIntent=ImageCms.Intent.PERCEPTUAL, outputMode="RGB")
        except (OSError, ImageCms.PyCMSError):
            pass
    if alpha is not None:
        rgb.putalpha(alpha)
    return rgb


def save_png(im: Image.Image, path: Path, **kw) -> None:
    im.save(path, "PNG", icc_profile=srgb_icc(), **kw)


def tag_png(path: Path) -> None:
    """Re-save an existing PNG (e.g. a Chrome screenshot, which Chrome writes untagged) with the sRGB profile."""
    with Image.open(path) as im:
        im.load()
        mode_ok = im.mode in ("RGB", "RGBA")
        img = im if mode_ok else im.convert("RGB")
        save_png(img, path)
