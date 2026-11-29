"""Optional AI-generated ENVIRONMENT assets (OpenAI GPT Image), with devotional guardrails.

What it is for: empty skies, cloud banks, water, pichwai cloth grounds, paper/silk/gold-leaf textures and
non-figurative ornament studies — the *stage* around authentic darshan photos. Never for likenesses.

Guardrails (all enforced in code):
1. Only these kinds: sky, clouds, water, texture, pattern-ground, ornament-study, light.
2. The prompt may not mention Bhagwan, the Gurus, deities, people, faces, murtis, text or logos (blocklist), and every
   request is wrapped with an explicit "no figures, no faces, no text" constraint.
3. Text-to-image only: no photo or artwork is ever uploaded to the model.
4. Every result is face-checked (YuNet). Any detected face rejects the asset.
5. Results land in `assets/environment/<id>.png` + `<id>.json` (prompt, model, time, checks) as **unapproved**;
   `bapsla env approve <id>` after a human has looked at it. Only approved assets are listed for use.
6. Approved assets are environment-only: they are never eligible for a darshan slot and give no devotional-focus
   credit in QA. Use them from templates as `{{assets}}/environment/<id>.png`.

Needs `OPENAI_API_KEY` in the environment (never stored in the repo). Model via `BAPSLA_IMAGE_MODEL`
(default `gpt-image-1`).
"""
from __future__ import annotations

import base64
import json
import os
import re
from datetime import datetime
from pathlib import Path

from bapsla import config, history

ENV_DIR = config.ASSETS / "environment"
KINDS = {
    "sky": "an empty sky, no ground objects",
    "clouds": "a soft bank of clouds, nothing else",
    "water": "a calm water surface with gentle reflections, nothing else",
    "texture": "a seamless flat material texture filling the frame",
    "pattern-ground": "a flat decorative textile ground pattern in the style of an Indian pichwai background, "
                      "non-figurative (flowers, leaves, geometric motifs only)",
    "ornament-study": "a non-figurative ornamental study (floral or geometric), centred on a plain background",
    "light": "abstract soft light: glow, bokeh, light rays on a dark background",
}
BLOCKED = re.compile(
    r"\b(swami\w*|maharaj|bhagwan|bhagavan|thakorji|ghanshyam|harikrishna|krishna|radha|rama?|shiva|ganesh\w*|"
    r"hanuman|deity|deities|god|goddess|divine figure|murti|idol|statue|guru\w*|saint|sadhu|monk|priest|person|people|"
    r"man|woman|child|children|boy|girl|face|faces|portrait|figure|figures|human|devotee\w*|crowd|body|hands?|"
    r"silhouette of (a )?(man|woman|person|saint)|text|letters?|words?|calligraphy|logo|baps|mandir with people)\b",
    re.I)
GUARD = ("Strictly environment only: absolutely no people, no faces, no human or divine figures, no idols or statues, "
         "no animals with faces in focus, no text, letters, numbers, signatures, watermarks or logos.")
SIZES = {"landscape": "1536x1024", "square": "1024x1024", "portrait": "1024x1536"}


class GuardrailError(ValueError):
    pass


def check_prompt(kind: str, prompt: str) -> str:
    if kind not in KINDS:
        raise GuardrailError(f"kind must be one of {', '.join(KINDS)}")
    hit = BLOCKED.search(prompt)
    if hit:
        raise GuardrailError(f"prompt mentions '{hit.group(0)}' — AI generation is for environment only, never "
                             "for Bhagwan, the Gurus, people or text. Use authentic photos for those.")
    return f"{KINDS[kind]}. {prompt.strip()}. {GUARD}"


def _call_openai(prompt: str, size: str, model: str) -> bytes:
    from bapsla import net
    key = os.environ.get("OPENAI_API_KEY")
    if not key:
        raise RuntimeError("OPENAI_API_KEY is not set — export it in your shell (never commit it)")
    data = net.post_json("https://api.openai.com/v1/images/generations",
                         {"model": model, "prompt": prompt, "size": size, "n": 1, "quality": "high"},
                         headers={"Authorization": f"Bearer {key}"})
    item = data["data"][0]
    if item.get("b64_json"):
        return base64.b64decode(item["b64_json"])
    return net.fetch_bytes(item["url"])


def _faces(path: Path) -> int:
    from bapsla.analyze import _face_detector, analyze
    if _face_detector() is None:  # fail closed: without a detector the "no faces" guardrail can't be checked
        raise GuardrailError("face detector unavailable (install opencv-python-headless) — refusing to accept "
                             "a generated image unchecked")
    return len(analyze(path).get("faces") or [])


def _check_id(asset_id: str) -> None:
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,60}", asset_id or ""):
        raise GuardrailError("id: lowercase letters, digits and dashes")


def generate(asset_id: str, kind: str, prompt: str, shape: str = "landscape", caller=_call_openai) -> dict:
    _check_id(asset_id)
    full = check_prompt(kind, prompt)
    model = os.environ.get("BAPSLA_IMAGE_MODEL", "gpt-image-1")
    ENV_DIR.mkdir(parents=True, exist_ok=True)
    png = ENV_DIR / f"{asset_id}.png"
    from io import BytesIO
    from PIL import Image
    from bapsla.colour import save_png, to_srgb
    with Image.open(BytesIO(caller(full, SIZES[shape], model))) as im:
        save_png(to_srgb(im), png)
    faces = _faces(png)
    rec = {"id": asset_id, "kind": kind, "prompt": prompt, "full_prompt": full, "model": model, "shape": shape,
           "created": datetime.now().isoformat(timespec="seconds"), "faces_detected": faces,
           "approved": False, "environment_only": True, "file": config.rel(png)}
    if faces:
        png.unlink(missing_ok=True)
        rec.update(rejected=f"{faces} face(s) detected — environment assets must contain no figures")
    (ENV_DIR / f"{asset_id}.json").write_text(json.dumps(rec, indent=2), encoding="utf-8")
    history.record("library", "env-generate", **{k: rec[k] for k in ("id", "kind", "model", "faces_detected")},
                   rejected=bool(faces))
    if faces:
        raise GuardrailError(rec["rejected"])
    return rec


def approve(asset_id: str, by: str = "") -> dict:
    _check_id(asset_id)
    meta = ENV_DIR / f"{asset_id}.json"
    rec = json.loads(meta.read_text(encoding="utf-8"))
    if rec.get("rejected"):
        raise GuardrailError(f"{asset_id} was rejected: {rec['rejected']}")
    rec.update(approved=True, approved_by=by, approved_at=datetime.now().isoformat(timespec="seconds"))
    meta.write_text(json.dumps(rec, indent=2), encoding="utf-8")
    history.record("feedback", "env-approved", id=asset_id, by=by)
    return rec


def list_assets(approved_only: bool = False) -> list[dict]:
    out = []
    for m in sorted(ENV_DIR.glob("*.json")):
        rec = json.loads(m.read_text(encoding="utf-8"))
        if not approved_only or rec.get("approved"):
            out.append({k: rec.get(k) for k in ("id", "kind", "approved", "faces_detected", "file", "prompt")})
    return out
