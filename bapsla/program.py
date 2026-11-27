"""Program packs: every screen set an event needs, in running order (e.g. a weekly Ravi Sabha).

Segments come from config/programs.json, or from an Ontime cue sheet (URL or exported JSON). Only segment
*kinds and topic titles* are taken from the cue sheet — never speakers, times, notes or links — because the
screens are meant to be clean and reusable. One palette is shared by all devotional segments so the whole
evening looks like one coherent show.
"""
from __future__ import annotations

import json
import re
from datetime import date
from pathlib import Path

from PIL import Image

from bapsla import categories, config, history, net, render
from bapsla.config import DESIGNS, ROOT, rel


def programs() -> dict:
    data = json.loads((config.CONFIG / "programs.json").read_text(encoding="utf-8"))
    return {k: v for k, v in data.items() if not k.startswith("$")}


def _clean_title(text: str) -> str:
    text = re.sub(r"^\s*[\w\s]*?[-–]\s*\d+\s*:\s*", "", text)        # "Speech- 1: X" -> "X"
    text = re.sub(r"^\s*(sant katha|katha|speech|pravachan|lecture|talk)\s*:\s*", "", text, flags=re.I)
    return _display_case(re.sub(r"\s+", " ", text).strip(" :-"))


_MINOR = {"a", "an", "and", "as", "at", "by", "for", "in", "of", "on", "or", "the", "to", "with"}


def _display_case(text: str) -> str:
    """Headline case for cue-sheet topics typed casually ("Swaminarayan sampraday" → "Swaminarayan Sampraday").
    Only all-lowercase words change; acronyms (BAPS) and deliberate casing are left alone."""
    words = text.split(" ")
    return " ".join(w[:1].upper() + w[1:] if w.islower() and (i == 0 or w not in _MINOR) else w
                    for i, w in enumerate(words))


def load_cuesheet(source: str) -> dict:
    """Ontime rundown from a URL (http://host:4001/...) or a saved JSON file."""
    if source.startswith("http"):
        base = re.match(r"(https?://[^/]+)", source).group(1)
        raw = json.loads(net.fetch_text(f"{base}/data/rundowns/current", max_age_sec=60, cache=False))
        try:
            raw["project"] = json.loads(net.fetch_text(f"{base}/data/project", max_age_sec=60, cache=False))
        except Exception:
            pass
    else:
        raw = json.loads(Path(source).read_text(encoding="utf-8"))
    return raw


def segments_from_cuesheet(raw: dict, rules: dict) -> list[dict]:
    entries = raw.get("entries") or {}
    segs: list[dict] = []
    group = None
    for eid in raw.get("flatOrder") or raw.get("order") or []:
        e = entries.get(eid) or {}
        title = e.get("title") or ""
        if e.get("type") == "group":
            group = title
            continue
        back = ((e.get("custom") or {}).get("Video_BackScreen") or "").lower()
        if back and "backdrop" not in back:
            continue  # videos / arti / ashtak play their own media
        text = title.lower()
        if any(w in text for w in rules.get("ignore", [])):
            continue
        kind = next((k for k, words in rules.items() if k != "ignore" and any(w in text for w in words)), None)
        if not kind:
            continue
        topic = _clean_title(title) if kind in ("katha", "lecture") else ""
        if kind in ("katha", "lecture") and not topic:
            continue
        key = (kind, topic.lower())
        if any((s["kind"], s.get("topic", "").lower()) == key for s in segs):
            continue
        segs.append({"kind": kind, "topic": topic, "group": group or ""})
    return segs


def _seg_args(seg: dict, prog: dict, d: date, palette: str | None) -> tuple[str, dict]:
    kinds = prog["kinds"]
    k = kinds[seg["kind"]]
    kw = {"event_date": d.isoformat(), **{a: v for a, v in (k.get("args") or {}).items()}}
    if seg.get("topic"):
        kw["title"] = seg["topic"]
        kw.setdefault("photo_query", None)
    if k["category"] not in ("professional", "murti") and palette:
        kw["palette"] = palette
    if seg.get("brand"):
        kw["brand"] = seg["brand"]
    return k["category"], kw


def make_program(program: str = "ravi-sabha", event_date: str | None = None, segments: list[str] | None = None,
                 cuesheet: str | None = None, palette: str | None = None, draft: bool = False,
                 animate: bool = False, log=print) -> dict:
    prog = programs()[program]
    d = (date.fromisoformat(event_date) if event_date else
         categories.next_sabha_date(weekdays=tuple(prog.get("weekdays", [5, 6])),
                                    default_weekday=prog.get("default_weekday", 6)))
    palette = palette or prog.get("palette")
    if cuesheet:
        segs = segments_from_cuesheet(load_cuesheet(cuesheet), prog["cuesheet_rules"])
    elif segments:
        segs = []
        for s in segments:
            kind, _, topic = s.partition(":")
            kind, _, brand = kind.partition("@")
            segs.append({"kind": kind.strip(), "topic": topic.strip(), "brand": brand.strip() or None})
    else:
        segs = [dict(s) for s in prog["default_segments"]]
    for must in prog.get("always", []):
        if not any(s["kind"] == must["kind"] for s in segs):
            segs.insert(0, dict(must)) if must.get("first") else segs.append(dict(must))

    pack_id = f"{d.isoformat()}-{program}"
    pack_dir = DESIGNS / pack_id
    pack_dir.mkdir(parents=True, exist_ok=True)
    items = []
    pack_used: list[str] = []  # photos already on screen earlier in this pack — each segment gets fresh darshan
    for i, seg in enumerate(segs, 1):
        if seg["kind"] not in prog["kinds"]:
            raise KeyError(f"Unknown segment kind '{seg['kind']}'. Known: {', '.join(prog['kinds'])}")
        cat, kw = _seg_args(seg, prog, d, palette)
        did = f"{pack_id}-{i:02d}-{render.slugify(seg.get('topic') or seg['kind'])}"
        log(f"[{i}/{len(segs)}] {seg['kind']}: {seg.get('topic') or '-'}  → {cat}")
        res = categories.make(cat, render_now=True, draft=draft, design_id=did, animate=animate and i == 1,
                              exclude_media_ids=pack_used if cat != "murti" else None, **kw)
        pack_used += [sl["media_id"] for s in res["screens"] for sl in (s.get("slots") or {}).values()
                      if isinstance(sl, dict) and sl.get("media_id")]
        items.append({"order": i, "kind": seg["kind"], "topic": seg.get("topic", ""), "category": cat,
                      "design_id": did, "preview": res["preview"], "qa": res["qa"]["status"],
                      "outputs": {s["position"]: s["png"] for s in res["screens"]}, "extras": res.get("extras", []),
                      "animation": res.get("animation")})
    sheet = contact_sheet(pack_dir / "pack-preview.png", items)
    pack = {"id": pack_id, "program": program, "date": d.isoformat(), "palette": palette,
            "source": "cuesheet" if cuesheet else ("segments" if segments else "default"), "items": items,
            "preview": rel(sheet)}
    (pack_dir / "pack.json").write_text(json.dumps(pack, ensure_ascii=False, indent=2), encoding="utf-8")
    history.record("designs", "program", pack_id=pack_id, program=program, date=d.isoformat(),
                   segments=[{"kind": i["kind"], "topic": i["topic"], "design_id": i["design_id"], "qa": i["qa"]}
                             for i in items])
    return pack


def contact_sheet(out: Path, items: list[dict]) -> Path:
    rows = [Image.open(ROOT / it["preview"]).convert("RGB") for it in items]
    w = max(r.width for r in rows)
    pad = 24
    h = sum(r.height for r in rows) + pad * (len(rows) + 1)
    sheet = Image.new("RGB", (w + 2 * pad, h), (10, 9, 12))
    y = pad
    for r in rows:
        sheet.paste(r, (pad, y))
        y += r.height + pad
    sheet.save(out)
    return out
