"""Coordinator: turn a plain-language request into a plan of screen sets, run it, and summarise.

  bapsla plan "ravi sabha this sunday plus diwali backdrop and a charities talk on blood drive"
  bapsla run  "<same text>"            (plan + execute + pack report)

Rules-based (offline, deterministic) — agents can refine the JSON plan before running it:
  bapsla plan "<text>" --json > plan.json ; edit ; bapsla run --plan plan.json
"""
from __future__ import annotations

import json
import re
from datetime import date, timedelta
from pathlib import Path

from bapsla import categories, config, history

WEEKDAYS = ["monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday"]


def resolve_date(text: str, today: date | None = None) -> date | None:
    today = today or date.today()
    t = text.lower()
    m = re.search(r"\b(20\d\d-\d\d-\d\d)\b", t)
    if m:
        return date.fromisoformat(m.group(1))
    if "today" in t or "tonight" in t:
        return today
    if "tomorrow" in t:
        return today + timedelta(days=1)
    for i, wd in enumerate(WEEKDAYS):
        if re.search(rf"\b(this |next |coming )?{wd}\b", t):
            delta = (i - today.weekday()) % 7
            if re.search(rf"\bnext {wd}\b", t) and delta == 0:
                delta = 7
            return today + timedelta(days=delta)
    return None


def _festival_in(text: str) -> str | None:
    t = text.lower()
    for fid, f in config.festivals().items():
        names = [fid.replace("-", " "), f["name_en"].lower(), *(n.lower() for n in f.get("calendar_names", [])),
                 *f.get("keywords", [])]
        if any(n and n in t for n in names):
            return fid
    return None


def _quoted_or_after(text: str, words: tuple[str, ...]) -> str:
    m = re.search(r"[\"“']([^\"”']{3,80})[\"”']", text)
    if m:
        return m.group(1).strip()
    for w in words:
        m = re.search(rf"\b{w}\b\s+(?:on|about|topic|:)?\s*([A-Za-z][\w ,&'-]{{2,60}})", text, re.I)
        if m:
            return re.split(r"\b(and|plus|with|on (?:sunday|saturday|monday|tuesday|wednesday|thursday|friday))\b",
                            m.group(1), flags=re.I)[0].strip(" ,.")
    return ""


def plan(text: str, today: date | None = None, offline: bool = False) -> dict:
    """Split a request into steps (one per screen set) with category + args."""
    today = today or date.today()
    when = resolve_date(text, today)
    steps: list[dict] = []
    kinds = r"(?:a |an |the )?(?:ravi ?sabha|kirtan|bhajan|pravachan|katha|murti|darshan|charit\w*|professional|" \
            r"seminar|lecture|shibir|generic|parampara|" + "|".join(re.escape(f["name_en"].lower()) for f in
                                                                      config.festivals().values()) + r"|\w+ (?:jayanti|purnima))"
    clauses = [c.strip() for c in re.split(r"\s*(?:\+|;|\balso\b|\bplus\b|\band then\b|,\s*and\b|\band\b(?=\s+" + kinds + r"))\s*",
                                          text, flags=re.I) if c.strip()]
    for c in clauses or [text]:
        lc = c.lower()
        d = resolve_date(c, today) or when
        if re.search(r"ravi ?sabha|weekly sabha|this week'?s sabha|cue ?sheet", lc):
            url = re.search(r"https?://\S+", c)
            steps.append({"kind": "program", "program": "ravi-sabha",
                          "args": {"event_date": (d or categories.next_sabha_date(today)).isoformat(),
                                   "cuesheet": url.group(0) if url else None}})
            continue
        fid = _festival_in(c)
        if fid:
            own = resolve_date(c, today)  # a festival's date comes from the utsav calendar unless stated in its clause
            steps.append({"kind": "category", "category": "festival",
                          "args": {"festival": fid, **({"event_date": own.isoformat()} if own else {})}})
            continue
        if re.search(r"charit|professional|seminar|lecture|corporate|health|walkathon|blood drive|conference", lc):
            brand = "baps-charities" if re.search(r"charit|walkathon|blood|health|relief|food drive", lc) else "baps-professional"
            title = _quoted_or_after(c, ("on", "about", "talk", "lecture", "seminar")) or "BAPS Charities"
            steps.append({"kind": "category", "category": "professional",
                          "args": {"title": title.title() if title.islower() else title, "brand": brand,
                                   **({"event_date": d.isoformat()} if d else {})}})
            continue
        if re.search(r"pravachan|katha|discourse|speech|talk", lc):
            topic = _quoted_or_after(c, ("pravachan", "katha", "discourse", "on", "about")) or "Pravachan"
            steps.append({"kind": "category", "category": "pravachan",
                          "args": {"title": topic, **({"event_date": d.isoformat()} if d else {})}})
            continue
        if re.search(r"kirtan|bhajan|music", lc):
            steps.append({"kind": "category", "category": "kirtan", "args": {**({"event_date": d.isoformat()} if d else {})}})
            continue
        if re.search(r"murti|darshan|thakorji|sinhasan|singhasan", lc):
            steps.append({"kind": "category", "category": "murti", "args": {}})
            continue
        if re.search(r"generic|background|artwork|parampara", lc):
            steps.append({"kind": "category", "category": "generic", "args": {}})
            continue
        m = re.search(r"(shibir|sabha|samaiyo|utsav|convention|parayan|mahila|yuvak|kishore|bal)\b", lc)
        if m:
            noise = r"\b(on|for|this|next|coming|today|tomorrow|screens?|backdrops?|animated|cinematic|temple-glow|" \
                    r"festive-sparkle|soft-matte|moonlight|20\d\d-\d\d-\d\d|" + "|".join(WEEKDAYS) + r")\b"
            title = _quoted_or_after(c, ()) or re.sub(r"\s+", " ", re.sub(noise, " ", c, flags=re.I)).strip().title()[:60]
            steps.append({"kind": "category", "category": "sabha",
                          "args": {"title": title, "photo_query": m.group(1),
                                   **({"event_date": d.isoformat()} if d else {})}})
    if any(w in text.lower() for w in ("animate", "animated", "moving", "gif", "motion")):
        for s in steps:
            s["args"]["animate"] = True
    for w in ("cinematic", "temple-glow", "festive-sparkle", "soft-matte", "moonlight"):
        if w.replace("-", " ") in text.lower() or w in text.lower():
            for s in steps:
                s["args"]["look"] = w
    return {"request": text, "today": today.isoformat(), "offline": offline, "steps": steps,
            "unmatched": [] if steps else ["Could not map the request; try: ravi sabha | <festival> | pravachan on X | "
                                           "kirtan | murti darshan | charities talk on X | shibir"]}


def run(p: dict, draft: bool = False, log=print) -> dict:
    from bapsla import net, program
    if p.get("offline"):
        net.set_offline(True)
    results = []
    for i, s in enumerate(p["steps"], 1):
        log(f"[{i}/{len(p['steps'])}] {s.get('category') or s.get('program')} {json.dumps(s['args'], ensure_ascii=False)}")
        if s["kind"] == "program":
            a = s["args"]
            pack = program.make_program(s["program"], event_date=a.get("event_date"), cuesheet=a.get("cuesheet"),
                                        draft=draft, animate=a.get("animate", False), log=log)
            results.append({"step": i, "pack": pack["id"], "preview": pack["preview"],
                            "qa": [it["qa"] for it in pack["items"]]})
        else:
            res = categories.make(s["category"], render_now=True, draft=draft, **s["args"])
            results.append({"step": i, "design_id": res["design_id"], "preview": res["preview"],
                            "qa": res["qa"]["status"], "animation": res.get("animation")})
    history.record("designs", "coordinator-run", request=p["request"], steps=len(p["steps"]), results=results)
    return {"request": p["request"], "results": results}


def load(path: str) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))
