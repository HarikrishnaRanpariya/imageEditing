"""Design concept documents: the thinking written down *before* a design is built.

Every design gets `designs/<id>/concept.md`. It is scaffolded from the spec (palette colours with their meaning,
suggested motifs and creative ideas from config/motifs.json) and must then be completed by the designer: intent,
why each colour and object, composition and light, the one memorable thing, references consulted, rejected ideas.
QA warns while the concept still contains TODO markers.
"""
from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from bapsla import config

TODO = "TODO"


@lru_cache(maxsize=None)
def library() -> dict:
    return json.loads((config.CONFIG / "motifs.json").read_text(encoding="utf-8"))


def _keywords(spec: dict) -> set[str]:
    words = {spec.get("category") or "sabha", spec.get("festival") or "", spec.get("palette") or ""}
    for scr in (spec.get("screens") or {}).values():
        words.update(str(scr.get("layout", "")).replace("/", " ").replace("-", " ").split())
    words.update(str((spec.get("event") or {}).get("title", "")).lower().replace("-", " ").split())
    return {w.lower() for w in words if w}


def suggest(keywords: set[str] | list[str], limit: int = 6) -> dict:
    """Motifs and ideas whose use_for/fits overlap the keywords (most overlap first)."""
    kw = {k.lower() for k in keywords}
    lib = library()

    def rank(items: dict, key: str) -> list[str]:
        scored = [(len(kw & set(v.get(key, []))), k) for k, v in items.items()]
        return [k for s, k in sorted(scored, key=lambda t: (-t[0], t[1])) if s > 0][:limit]

    ideas = {i["id"]: i for i in lib["ideas"]}
    return {"motifs": rank(lib["motifs"], "use_for"), "ideas": rank(ideas, "fits")}


def _palette_lines(palette: str | None) -> list[str]:
    pal = config.theme().get("palettes", {}).get(palette or config.theme().get("default_palette"), {})
    lines = [f"Palette `{palette}` — {pal.get('label', '')}".rstrip(" —")]
    for role in ("bg1", "bg2", "bg3", "accent", "accent2", "text"):
        if role in pal:
            lines.append(f"- `{role}` {pal[role]} — {TODO}: why this colour here (what it means, what it does for the darshan)")
    lines.append("")
    lines.append("Colour meanings to draw from (config/motifs.json → colours):")
    for k, v in library()["colours"].items():
        lines.append(f"- **{k}** {', '.join(v['hex'])}: {v['meaning']}")
    return lines


def scaffold(spec: dict) -> str:
    lib = library()
    sug = suggest(_keywords(spec))
    ev = spec.get("event") or {}
    motif_lines = [f"- **{lib['motifs'][m]['name']}** ({lib['motifs'][m]['name_gu']}) — {lib['motifs'][m]['meaning']} "
                   f"_Rule:_ {lib['motifs'][m]['rules']}" for m in sug["motifs"]]
    idea_lines = [f"- `{i['id']}` — {i['idea']}" for i in lib["ideas"] if i["id"] in sug["ideas"]]
    layouts = ", ".join(f"{k}: `{v.get('layout')}`" for k, v in (spec.get("screens") or {}).items())
    parts = [
        f"# Concept — {ev.get('title', spec['id'])}",
        "",
        f"Design `{spec['id']}` · {ev.get('date', '')} · category `{spec.get('category', 'sabha')}`"
        + (f" · festival `{spec['festival']}`" if spec.get("festival") else "") + f" · layouts {layouts}",
        "",
        "Write this *before* building or changing the design (see `.github/skills/screen-art-direction`). Replace every",
        f"{TODO}; QA warns until none remain.",
        "",
        "## 1. Intent",
        f"{TODO}: what should a devotee feel in the first two seconds? Who is the darshan (Thakorji / Swamishri) and why",
        "does this event call for this mood?",
        "",
        "## 2. Name of the look",
        f"{TODO}: 2–3 words rooted in temple / sacred-art vernacular (e.g. \"Gold leaf on ink\", \"Sandhya\", \"Modern pichwai\").",
        "",
        "## 3. Thought behind every colour",
        *_palette_lines(spec.get("palette")),
        "",
        "## 4. Objects and motifs (and why)",
        "Suggested from the motif library — keep only what serves the intent; one ornament family per set:",
        *(motif_lines or ["- (no match — browse `scripts/bapsla motifs`)"]),
        f"{TODO}: chosen motifs, what each means here, and how it is generated (SVG / ornaments fn / technique).",
        "",
        "## 5. Creative idea",
        *(idea_lines or ["- (browse `scripts/bapsla motifs --ideas`)"]),
        f"{TODO}: the one memorable thing (spend boldness in one place) and how it is executed.",
        "",
        "## 6. Composition, depth and light",
        f"{TODO}: grid/axis; background → midground → foreground; one light source and its direction; where the eye",
        "lands first, second, third; what stays empty.",
        "",
        "## 7. Typography",
        f"{TODO}: Gujarati display + English companion, scale, tracking; what text is *not* on screen and why.",
        "",
        "## 8. References consulted",
        f"{TODO}: links (Google, Pinterest, Canva, Behance, baps.org galleries, books) and what was taken from each.",
        "",
        "## 9. Rejected ideas",
        f"{TODO}: what was tried or considered and why it was dropped.",
        "",
        "## 10. Faithfulness check",
        "Modern changes the design language only (satsang-content instructions). List the source of every element:",
        f"- Mandir shown: {TODO} (id from `scripts/bapsla mandir list` + page URL, or \"none\"; never an invented building)",
        f"- Murti / guru photos: {TODO} (media ids — authentic, unretouched, murti not smaller than the guru)",
        f"- Text & scripture: {TODO} (verbatim with reference; names and honorifics exact)",
        "",
    ]
    return "\n".join(parts)


def path(design_id: str) -> Path:
    return config.DESIGNS / design_id / "concept.md"


def ensure(spec: dict) -> Path:
    p = path(spec["id"])
    if not p.exists():
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(scaffold(spec), encoding="utf-8")
    return p


def status(design_id: str) -> dict:
    p = path(design_id)
    if not p.exists():
        return {"status": "missing", "todos": None}
    n = p.read_text(encoding="utf-8").count(TODO)
    return {"status": "draft" if n else "ready", "todos": n}
