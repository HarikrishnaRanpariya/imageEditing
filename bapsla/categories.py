"""Design-category spec builders: sabha, kirtan, pravachan, festival, murti, murti-classic, generic, professional.

Model: one CENTRE design + one SIDE design. The side design is rendered for the first side screen and repeated on
every other side screen with the layout mirrored (`same_as` + `mirror`), so both halves of the hall see the same
image facing the centre. Text is minimal by default (titles only) so images stay reusable week to week.
Everything works offline when the needed photos / scripture / calendar are already cached.
"""
from __future__ import annotations

import copy
from datetime import date, datetime, timedelta
from pathlib import Path

from bapsla import config, content, history, net, render


def _date_text(d: date) -> str:
    return d.strftime("%A, %d %B %Y")


def next_sabha_date(today: date | None = None, weekdays: tuple[int, ...] = (5, 6), default_weekday: int = 6) -> date:
    """Ravi Sabha is on Saturday/Sunday: today if it is one of those days, otherwise the coming Sunday."""
    today = today or date.today()
    if today.weekday() in weekdays:
        return today
    return today + timedelta(days=(default_weekday - today.weekday()) % 7)


def festival_event(fid: str, on: str | None = None, year: int | None = None) -> dict | None:
    """The festival's calendar entry (date, Gujarati name, tithi) from the anirdesh utsav calendar.

    on=YYYY-MM-DD: the entry nearest that date (±3 days); otherwise the next occurrence on/after today
    (or within `year`). Returns None when the calendar is unavailable (offline and not cached)."""
    fest = config.festivals()[fid]
    names = {n.lower() for n in fest.get("calendar_names", [])}
    target = date.fromisoformat(on) if on else None
    years = [target.year] if target else ([year] if year else [date.today().year, date.today().year + 1])
    events = []
    off = fest.get("offset_from")
    for y in years:
        try:
            cal = content.utsav_calendar(y)
        except (net.OfflineError, RuntimeError, OSError):
            continue
        events += [e for e in cal if e["name_en"].lower() in names]
        if off and not events:  # e.g. Annakut = the day after Diwali (Nutan Varsh)
            for e in cal:
                if e["name_en"].lower() == off["name"].lower():
                    d = (date.fromisoformat(e["date"]) + timedelta(days=off["days"])).isoformat()
                    events.append({"date": d, "name_en": fest["name_en"], "name_gu": fest.get("name_gu", "અન્નકૂટ"),
                                   "tithi_gu": "", "tithi_en": f"{off['days']} day after {off['name']}"})
    if target:
        near = [e for e in events if abs((date.fromisoformat(e["date"]) - target).days) <= 3]
        return near[0] if near else None
    if year:
        return events[0] if events else None
    upcoming = sorted((e for e in events if e["date"] >= date.today().isoformat()), key=lambda e: e["date"])
    return upcoming[0] if upcoming else None




def _screens(spec: dict, center_layout: str, side_layout: str) -> None:
    first_side = None
    for s in config.venue_screens(spec["venue"]):
        if s["kind"] == "center":
            spec["screens"][s["position"]] = {"layout": center_layout, "slots": {}}
        elif first_side is None:
            first_side = s["position"]
            spec["screens"][s["position"]] = {"layout": side_layout, "slots": {}}
        else:
            spec["screens"][s["position"]] = {"same_as": first_side}


def _main_side(spec: dict) -> dict | None:
    return next((e for e in spec["screens"].values() if "layout" in e and render.layouts()[e["layout"]]["kind"] == "side"), None)


def _center(spec: dict) -> dict | None:
    return next((e for e in spec["screens"].values() if "layout" in e and render.layouts()[e["layout"]]["kind"] == "center"), None)


def _apply_slot_specs(spec: dict, slot_specs: dict) -> None:
    """Apply {slot_name: slot_spec} to whichever of the set's layouts has that slot."""
    for entry in spec["screens"].values():
        if "layout" not in entry:
            continue
        for slot in render.layouts()[entry["layout"]]["slots"]:
            if slot in slot_specs:
                entry["slots"][slot] = {**copy.deepcopy(slot_specs[slot]), "replace": True}


def build(category: str, *, title: str = "", title_gu: str = "", subtitle: str = "", event_date: str | None = None,
          venue: str | None = None, palette: str | None = None, design_id: str | None = None,
          center: str | None = None, side: str | None = None, quote: dict | None = None,
          telecast: bool | int | None = None, detail: bool = False, show_date: bool = False, animate: bool = False,
          photo_query: str | None = None, image: str | None = None,
          # kirtan
          kirtan: str | None = None, lyrics: bool = False, lyrics_file: str | None = None, kirtan_title_gu: str = "",
          poet_gu: str = "",
          # pravachan
          speaker: str = "", image_side: str = "left", points: list[str] | None = None,
          # festival
          festival: str | None = None, year: int | None = None,
          # murti
          mandir: str | None = None,
          # generic / professional
          background: str | None = None, brand: str | None = None, look: str | None = None) -> dict:
    cats = config.categories()
    if category not in cats:
        raise KeyError(f"Unknown category '{category}'. Known: {', '.join(cats)}")
    cat = cats[category]
    defaults = cat.get("defaults", {})
    fest, fest_event = None, None
    if category == "festival":
        if not festival or festival not in config.festivals():
            raise KeyError(f"--festival required; one of: {', '.join(config.festivals())}")
        fest = config.festivals()[festival]
        fest_event = festival_event(festival, on=event_date, year=year)
        if not event_date:
            if not fest_event:
                raise LookupError(f"Could not find {festival} in the utsav calendar (offline?). Pass --date YYYY-MM-DD.")
            event_date = fest_event["date"]
    d = date.fromisoformat(event_date) if event_date else date.today()

    center_layout = center or cat["layouts"]["center"]
    side_layout = side or cat["layouts"]["side"]
    if fest:
        center_layout = center or fest.get("layouts", {}).get("center", center_layout)
        side_layout = side or fest.get("layouts", {}).get("side", side_layout)
        title = title or fest["name_en"]
        title_gu = title_gu or fest.get("name_gu") or (fest_event or {}).get("name_gu", "")
        background = background or fest.get("background")
        # Artwork-led sets take the artwork's palette so side and centre screens share one colour theme.
        art_led = background and "background" in fest.get("layouts", {}).get("center", "")
        palette = palette or (config.backgrounds()[background].get("palette") if art_led else fest.get("palette"))
    if category == "sabha" and photo_query and not center:
        center_layout = cat.get("topic_center", center_layout)
    if category == "professional" and (photo_query or image) and not center:
        center_layout = cat.get("photo_center", center_layout)
    explicit_title = bool(title)
    title = title or defaults.get("title", "")
    # A topic given only in English must not be paired with the generic Gujarati label ("પ્રવચન"):
    # the topic itself is the headline.
    title_gu = title_gu or ("" if explicit_title and category == "pravachan" else defaults.get("title_gu", ""))
    if explicit_title and not title_gu:
        title_gu = config.glossary_gu(title)
    if "background" in center_layout or "background" in side_layout:
        background = background or cat.get("background") or "parampara-cosmic"
        bgs = config.backgrounds()
        if background not in bgs:
            raise KeyError(f"Unknown background '{background}'. Known: {', '.join(bgs)}")
        bp = bgs[background].get("palette", "")
        palette = palette or (bp if not bp.startswith("brand:") else None)

    spec: dict = {
        "id": design_id or f"{d.isoformat()}-{category}-{render.slugify(title or category)}",
        "category": category, "created": datetime.now().isoformat(timespec="seconds"),
        "venue": venue or config.venues()["default_venue"], "theme": "satsang",
        "text_level": "detailed" if detail else cat.get("text_level", "minimal"),
        "event": {"title": title, "title_gu": title_gu, "subtitle": subtitle, "date": d.isoformat(),
                  "date_text": _date_text(d), "show_date": show_date},
        "screens": {},
    }
    if category == "professional":
        spec["brand"] = brand or cat.get("brand")
        if spec["brand"] not in render.brands():
            raise KeyError(f"Unknown brand '{spec['brand']}'. Known: {', '.join(render.brands())}")
        spec["palette"] = palette or f"brand:{spec['brand']}"
    else:
        spec["palette"] = palette or cat.get("palette") or config.theme()["default_palette"]
    spec["look"] = look or (fest or {}).get("look") or cat.get("look") or "none"
    if background:
        spec["background"] = background
    if cat.get("art"):
        spec["art"] = cat["art"]
    if animate:
        spec["animate"] = True
    _screens(spec, center_layout, side_layout)

    if telecast is None:
        telecast = cat.get("telecast_pct")
    if telecast:
        spec["telecast_pct"] = int(telecast if not isinstance(telecast, bool) else cat.get("telecast_pct") or 33)
        spec["telecast_shape"] = cat.get("telecast_shape", "band")
        if cat.get("telecast_width_pct"):
            spec["telecast_width_pct"] = cat["telecast_width_pct"]

    for pos_kind, slots in (cat.get("slot_defaults") or {}).items():
        entry = _main_side(spec) if pos_kind == "side" else _center(spec)
        for slot, ss in slots.items():
            if entry is not None:
                entry["slots"][slot] = {**copy.deepcopy(ss), "replace": True}

    c = _center(spec)
    sd = _main_side(spec)
    for pos_kind, o in (cat.get("options") or {}).items():
        entry = sd if pos_kind == "side" else c
        if entry is not None and entry.get("layout") in (center_layout, side_layout):
            entry.setdefault("options", {}).update(o)
    if photo_query and c is not None:
        target = next((k for k in render.layouts()[c["layout"]]["slots"] if k in ("hero", "photo", "topic")), None)
        if target:
            prefer_guru = category not in ("professional",)
            q = {"text": photo_query}
            if prefer_guru:  # topic photo that still keeps Swamishri the focus
                q.update(subject="mahant-swami", require_faces=True, min_face_area=0.003)
            if target in ("hero", "topic"):
                q["orientation"] = "landscape"  # wide centre slots: avoid portrait photos in a blurred band
            c["slots"][target] = {"query": q, "replace": True,
                                  "fallback": {k: v for k, v in q.items() if k != "orientation"} if prefer_guru else
                                  render.layouts()[c["layout"]]["slots"][target].get("query", {})}
    if image and c is not None:
        target = next((k for k in render.layouts()[c["layout"]]["slots"] if k in ("hero", "photo", "topic")), None)
        if target:
            c["slots"][target] = {"file": image} if Path(image).suffix else {"media_id": image}

    if category == "kirtan":
        rec = None
        if lyrics_file:
            text = Path(lyrics_file).read_text(encoding="utf-8")
            rec = content.kirtan_from_text(text, kirtan_title_gu or title_gu, poet_gu, ref=kirtan_title_gu)
            spec["kirtan"] = rec
        elif kirtan:
            part, _, no = kirtan.partition(".")
            content.kirtan(int(part), int(no))
            spec["kirtan"] = {"source": "kirtan", "part": int(part), "number": int(no)}
        if spec.get("kirtan") and (lyrics or lyrics_file):
            spec["slides"] = {"layout": "side/lyrics", "format": "side-1900x1080"}
        if spec.get("kirtan") and not detail and c is not None:
            c.setdefault("text", {}).update(kirtan_title_gu="", kirtan_poet_gu="")

    if category == "pravachan":
        if c is not None and not photo_query and not image and c["layout"] == "center/pravachan":
            # Vary the topic photo between kathas of the same sabha (seeded by topic).
            c["slots"]["topic"] = {"query": {"subject": "mahant-swami", "scene": "sabha", "require_faces": True,
                                             "orientation": "landscape", "min_face_area": 0.004},
                                   "replace": True, "pick": sum(map(ord, title)) % 5,
                                   "fallback": {"subject": "mahant-swami", "require_faces": True}}
        if detail and speaker:
            spec["event"]["subtitle"] = subtitle or speaker
        if c is not None and c["layout"] in ("center/pravachan", "center/pravachan-stage"):
            c.setdefault("options", {})["image_side"] = image_side
        if sd is not None and points:
            sd["options"] = {"points": points}

    if fest:
        spec["festival"] = festival
        if detail:
            spec["event"]["significance_en"] = fest.get("significance_en", "")
        if fest_event:
            spec["event"]["tithi_gu"] = fest_event["tithi_gu"]
            spec["event"]["tithi_en"] = fest_event["tithi_en"]
            spec["event"]["calendar_source"] = content.UTSAV_URL.format(year=d.year)
        _apply_slot_specs(spec, fest.get("slots") or {})
        if fest.get("motifs"):
            spec["motifs"] = fest["motifs"]

    if category in ("murti", "murti-classic"):
        spec["mandir"] = mandir or "los-angeles"

    if category == "professional":
        spec["extras"] = copy.deepcopy(cat.get("extras", []))
        if (photo_query or image) and sd is not None:
            sd["slots"]["photo"] = copy.deepcopy(c["slots"].get("photo", {})) if c else {}

    for entry in spec["screens"].values():
        if entry.get("layout") == "side/quote":
            q = quote
            if not q:
                try:
                    v = content.pick_short_vato(int(d.strftime("%Y%m%d")))
                    q = {"source": "vato", "prakaran": v["prakaran"], "number": v["number"]}
                except Exception:
                    q = None
            if q:
                entry["quote"] = q
    return spec


def make(category: str, render_now: bool = True, draft: bool = False, exclude_media_ids: list[str] | None = None,
         **kw) -> dict:
    spec = build(category, **kw)
    if exclude_media_ids:
        spec["exclude_media_ids"] = sorted(set(exclude_media_ids))
    render.save_spec(spec)
    from bapsla import concept
    concept.ensure(spec)  # new designs start with their thinking (never overwrites an existing concept)
    history.record("designs", "spec", design_id=spec["id"], category=category, festival=spec.get("festival"),
                   brand=spec.get("brand"), title=spec["event"]["title"], palette=spec["palette"],
                   offline=net.is_offline(), layouts={k: v.get("layout", "same_as:" + str(v.get("same_as")))
                                                       for k, v in spec["screens"].items()})
    if not render_now:
        return {"design_id": spec["id"], "spec": config.rel(render.design_dir(spec["id"]) / "spec.json")}
    return render.render(spec["id"], draft=draft)


def research_festival(fid: str, years: list[int], download: bool = True, log=print) -> dict:
    """Index (and download) past vicharan galleries of a festival, using exact past dates from the utsav calendar."""
    from datetime import timedelta
    from bapsla import library
    found = []
    for y in years:
        ev = festival_event(fid, year=y)
        if not ev:
            log(f"{y}: {fid} not found in the utsav calendar")
            continue
        d = date.fromisoformat(ev["date"])
        log(f"{y}: {ev['name_en']} on {d} ({ev['tithi_en']})")
        res = library.sync(d - timedelta(days=1), d + timedelta(days=1), download=download, log=log)
        found.append({"year": y, "date": ev["date"], "pages": res["pages"], "new_images": res["new_images"]})
    library.retag()
    history.record("library", "festival-research", festival=fid, years=years, results=found)
    return {"festival": fid, "results": found}
