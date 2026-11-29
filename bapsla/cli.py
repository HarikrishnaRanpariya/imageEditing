"""Command line interface:  scripts/bapsla <group> <command> [...]   (add --json for machine output)."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys
from datetime import date, timedelta

from bapsla import config, history


def _out(data, as_json: bool) -> None:
    if as_json:
        print(json.dumps(data, ensure_ascii=False, indent=2, default=str))
        return
    if isinstance(data, (list, tuple)):
        for row in data:
            print(row if isinstance(row, str) else json.dumps(row, ensure_ascii=False, default=str))
    elif isinstance(data, dict):
        for k, v in data.items():
            print(f"{k}: {v if not isinstance(v, (dict, list)) else json.dumps(v, ensure_ascii=False, default=str)}")
    else:
        print(data)


def _quote_arg(text: str | None) -> dict | None:
    """vato:1.25  |  vachanamrut:12  |  None"""
    if not text:
        return None
    src, _, ref = text.partition(":")
    if src in ("vato", "sv"):
        p, _, n = ref.partition(".")
        return {"source": "vato", "prakaran": int(p), "number": int(n)}
    if src in ("vachanamrut", "vach"):
        return {"source": "vachanamrut", "number": int(ref)}
    if src in ("diksha", "sd"):
        return {"source": "diksha", "number": int(ref)}
    raise SystemExit(f"Bad --quote '{text}'. Use vato:<prakaran>.<number>, vachanamrut:<number> or diksha:<number>")


def cmd_screens(a):
    v = config.venues()
    return {"default_venue": v["default_venue"], "formats": config.screens(),
            "venues": {k: config.venue_screens(k) for k in v["venues"]}}


def cmd_library(a):
    from bapsla import library
    log = (lambda *_: None) if a.json else (lambda m: print(m, file=sys.stderr))
    if a.cmd == "sync":
        if a.since:
            start = date.fromisoformat(a.since)
            end = date.fromisoformat(a.until) if a.until else date.today()
        else:
            end = date.today()
            start = end - timedelta(days=a.days)
        return library.sync(start, end, download=not a.no_download, analyze=not a.no_analyze,
                            refresh_index=a.refresh_index, log=log)
    if a.cmd == "search":
        rows = library.search(subject=a.subject, scene=a.scene, text=a.text, orientation=a.orientation,
                              since=a.since, until=a.until, festival=a.festival, limit=a.limit,
                              exclude_subjects=a.exclude or None, require_faces=a.faces)
        keep = ("media_id", "date", "location", "caption", "orientation", "width", "height", "score",
                "used_count", "tags", "local_web", "web_url")
        return [{k: r.get(k) for k in keep} for r in rows]
    if a.cmd == "show":
        return library.get(a.media_id) or {"error": "not found"}
    if a.cmd == "fetch":
        return {"media_id": a.media_id, "render_image": config.rel(library.ensure_render_image(a.media_id))}
    if a.cmd == "stats":
        return library.stats()
    if a.cmd == "retag":
        return {"retagged": library.retag()}
    if a.cmd == "reanalyze":
        return {"reanalyzed": library.reanalyze(log)}


def cmd_content(a):
    from bapsla import content
    if a.cmd == "vato":
        return content.vato(a.prakaran, a.number, refresh=a.refresh)
    if a.cmd == "vachanamrut":
        if a.quote or a.para_en is not None or a.para_gu is not None:
            return content.vachanamrut_quote(a.number, lang=a.lang, para_en=a.para_en, para_gu=a.para_gu)
        return content.vachanamrut(a.number, refresh=a.refresh)
    if a.cmd == "diksha":
        return content.diksha(a.number, refresh=a.refresh)
    if a.cmd == "sites":
        return content.anirdesh_sites()
    if a.cmd == "pick-vato":
        return content.pick_short_vato(a.seed if a.seed is not None else int(date.today().strftime("%Y%m%d")),
                                       max_en=a.max_en)
    if a.cmd == "search":
        return content.search_cached(a.query)
    if a.cmd == "kirtan":
        part, _, no = a.ref.partition(".")
        rec = content.kirtan(int(part), int(no), refresh=a.refresh)
        return {k: v for k, v in rec.items() if k != "stanzas_gu"} | {"stanzas": len(rec["stanzas_gu"])}


def _spec_from_args(a):
    from bapsla import render
    schedule = None
    if a.schedule:
        schedule = [dict(zip(("time", "item"), s.split("|", 1))) for s in a.schedule]
    overrides = {k: getattr(a, k) for k in ("left", "center", "right") if getattr(a, k, None)}
    spec = render.new_spec(a.title, event_date=a.date, title_gu=a.title_gu or "", subtitle=a.subtitle or "",
                           venue=a.venue, palette=a.palette, festival=a.festival, layouts_override=overrides,
                           quote=_quote_arg(a.quote), schedule=schedule, design_id=a.id)
    render.save_spec(spec)
    from bapsla import concept
    concept.ensure(spec)
    history.record("designs", "spec", design_id=spec["id"], title=a.title, palette=spec["palette"],
                   layouts={k: v["layout"] for k, v in spec["screens"].items()})
    return spec


def cmd_design(a):
    from bapsla import render, qa
    if a.cmd == "layouts":
        return {k: {"kind": v["kind"], "description": v["description"], "slots": list(v["slots"])}
                for k, v in render.layouts().items()}
    if a.cmd == "new":
        spec = _spec_from_args(a)
        return {"design_id": spec["id"], "spec": config.rel(render.design_dir(spec["id"]) / "spec.json"),
                "concept": config.rel(render.design_dir(spec["id"]) / "concept.md"),
                "next": "write the concept (thinking first), then render --draft"}
    if a.cmd == "concept":
        from bapsla import concept
        spec = render.load_spec(a.design_id)
        p = concept.ensure(spec)
        return {"concept": config.rel(p), **concept.status(a.design_id),
                "suggested": concept.suggest(concept._keywords(spec))}
    if a.cmd == "render":
        return _summarise(render.render(a.design_id, draft=a.draft, animate=a.animate or None))
    if a.cmd == "auto":
        spec = _spec_from_args(a)
        return _summarise(render.render(spec["id"], draft=a.draft))
    if a.cmd == "qa":
        res = json.loads((render.design_dir(a.design_id) / "render.json").read_text(encoding="utf-8"))
        report = qa.check(render.load_spec(a.design_id), res["screens"])
        history.record("designs", "qa", design_id=a.design_id, status=report["status"])
        return report
    if a.cmd == "list":
        rows = []
        for d in sorted(config.DESIGNS.glob("*/spec.json")):
            spec = json.loads(d.read_text(encoding="utf-8"))
            rj = d.parent / "render.json"
            status = json.loads(rj.read_text(encoding="utf-8"))["qa"]["status"] if rj.exists() else "not-rendered"
            rows.append({"id": spec["id"], "title": spec["event"]["title"], "palette": spec.get("palette"),
                         "qa": status})
        return rows


def _summarise(res: dict) -> dict:
    return {"design_id": res["design_id"], "draft": res["draft"], "preview": res["preview"],
            "outputs": {s["position"]: {"png": s["png"], "layout": s["layout"], "mirror_of": s.get("same_as"),
                                        "images": {k: v.get("media_id") or v.get("path") for k, v in s["slots"].items()}}
                        for s in res["screens"]},
            "extras": res.get("extras", []), "slides": res.get("slides", []), "animation": res.get("animation"),
            "qa_status": res["qa"]["status"],
            "qa_issues": [c for c in res["qa"]["checks"] if c["level"] in ("warn", "fail")],
            "qa_notes": [c["message"] for c in res["qa"]["checks"] if c["level"] == "info"]}


def cmd_make(a):
    from bapsla import categories, program
    log = (lambda *_: None) if a.json else (lambda m: print(m, file=sys.stderr))
    if a.sync and not a.offline_flag:
        _online_refresh(a)
    if a.category in ("ravi-sabha", "program"):
        prog = "ravi-sabha" if a.category == "ravi-sabha" else a.program
        return program.make_program(prog, event_date=a.date, segments=a.segment, cuesheet=a.cuesheet,
                                    palette=a.palette, draft=a.draft, animate=a.animate, log=log)
    kw = dict(title=a.title or "", title_gu=a.title_gu or "", subtitle=a.subtitle or "", event_date=a.date,
              venue=a.venue, palette=a.palette, design_id=a.id, quote=_quote_arg(getattr(a, "quote", None)),
              center=a.center, side=a.side, detail=a.detail, show_date=a.show_date, animate=a.animate,
              photo_query=a.photo_query, image=a.image, look=a.look)
    if a.no_telecast:
        kw["telecast"] = False
    elif a.telecast:
        kw["telecast"] = a.telecast
    cat = a.category
    if cat == "kirtan":
        kw.update(kirtan=a.kirtan, lyrics=a.lyrics, lyrics_file=a.lyrics_file, kirtan_title_gu=a.kirtan_title_gu or "",
                  poet_gu=a.poet_gu or "")
    if cat == "pravachan":
        kw.update(speaker=a.speaker or "", image_side=a.image_side, points=a.point)
        kw["title"] = a.topic or kw["title"]
        kw["title_gu"] = a.topic_gu or kw["title_gu"]
    if cat == "festival":
        kw.update(festival=a.festival, year=a.year)
    if cat in ("murti", "murti-classic"):
        kw.update(mandir=a.mandir)
    if cat == "professional":
        kw.update(brand=a.brand)
    if getattr(a, "background", None):
        kw["background"] = a.background
    res = categories.make(cat, render_now=not a.spec_only, draft=a.draft, **kw)
    return res if a.spec_only else _summarise(res)


def _online_refresh(a):
    from bapsla import library, murti
    log = (lambda *_: None) if a.json else (lambda m: print(m, file=sys.stderr))
    try:
        library.sync_recent(days=3, log=log)
        if a.category in ("murti", "kirtan"):
            murti.sync(getattr(a, "mandir", None) or "los-angeles", days=1, log=log)
    except Exception as e:  # never block a design on a refresh
        log(f"sync skipped: {e}")


def cmd_festival(a):
    from bapsla import categories, content
    if a.cmd == "list":
        return {k: {"name": v["name_en"], "palette": v.get("palette"), "motifs": v.get("motifs", []),
                    "significance": v.get("significance_en", "")} for k, v in config.festivals().items()}
    if a.cmd == "dates":
        events = content.utsav_calendar(a.year, refresh=a.refresh)
        wanted = {n.lower(): fid for fid, f in config.festivals().items() for n in f.get("calendar_names", [])}
        return [{**e, "festival_id": wanted.get(e["name_en"].lower())} for e in events
                if a.all or e["name_en"].lower() in wanted]
    if a.cmd == "next":
        return categories.festival_event(a.festival) or {"error": "not found (offline and not cached?)"}
    if a.cmd == "research":
        years = a.years or [date.today().year - 1]
        log = (lambda *_: None) if a.json else (lambda m: print(m, file=sys.stderr))
        return categories.research_festival(a.festival, years, download=not a.no_download, log=log)


def cmd_murti(a):
    from bapsla import murti
    if a.cmd == "sync":
        log = (lambda *_: None) if a.json else (lambda m: print(m, file=sys.stderr))
        return murti.sync(a.mandir, days=a.days, on=a.date, log=log)
    if a.cmd == "list":
        return murti.mandirs()


def cmd_backgrounds(a):
    import shutil
    from PIL import Image
    if a.cmd == "list":
        from bapsla import render
        return {"backgrounds": {k: {"label": v["label"], "file": v["file"], "zones": list(v.get("zones", {})),
                                    "windows": list(v.get("windows", {}))} for k, v in config.backgrounds().items()},
                "brands": {k: v["label"] for k, v in render.brands().items()}}
    if a.cmd == "add":
        src = config.Path(a.file)
        dest = config.ASSETS / "backgrounds" / f"{a.id}{src.suffix.lower()}"
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(src, dest)
        with Image.open(dest) as im:
            w, h = im.size
        path = config.CONFIG / "backgrounds.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data[a.id] = {"file": config.rel(dest), "label": a.label or a.id, "palette": a.palette or "night-indigo",
                      "subjects": a.subject or [], "figure_span": [0.25, 0.75],
                      "zones": {"left": [0.025, 0.16, 0.2, 0.66], "right": [0.775, 0.16, 0.2, 0.66]},
                      "style": a.style, "provided_by": "user"}
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        history.record("library", "background-add", id=a.id, file=config.rel(dest), size=[w, h])
        return {"id": a.id, "file": config.rel(dest), "size": [w, h],
                "note": "Default text zones are the outer 20% on each side - verify they don't cover any figure."}


def cmd_plan(a):
    from bapsla import coordinator
    return coordinator.plan(" ".join(a.request), offline=a.offline_flag)


def cmd_run(a):
    from bapsla import coordinator
    log = (lambda *_: None) if a.json else (lambda m: print(m, file=sys.stderr))
    p = coordinator.load(a.plan) if a.plan else coordinator.plan(" ".join(a.request), offline=a.offline_flag)
    if not p["steps"]:
        return p
    return coordinator.run(p, draft=a.draft, log=log)


def cmd_deliver(a):
    from bapsla import deliver
    return {"package": config.rel(deliver.package(a.design_id))}


def cmd_look(a):
    from bapsla import finishing, render
    if a.cmd == "list":
        return {k: v["label"] for k, v in finishing.looks().items()}
    res = json.loads((render.design_dir(a.design_id) / "render.json").read_text(encoding="utf-8"))
    out = []
    for s in res["screens"]:
        png = config.ROOT / s["png"]
        raw = png.with_suffix(".raw.png")
        if raw.exists():
            raw.replace(png)  # start from the un-finished render
        out.append(finishing.apply_look(png, a.look, s.get("protect") or []))
    history.record("designs", "look", design_id=a.design_id, look=a.look)
    return out


def cmd_history(a):
    if a.cmd == "show":
        return history.read(a.stream, limit=a.limit, action=a.action, contains=a.contains)
    if a.cmd == "log":
        data = json.loads(a.data) if a.data else {}
        return history.record(a.stream, a.action, **data)


def cmd_research(a):
    from bapsla import research
    if a.cmd == "add":
        return research.add(a.url, a.title, a.tag or [], a.notes or "")
    return research.search(a.query or "")


def cmd_mandir(a):
    from bapsla import config as _c, mandirs
    if a.cmd == "fetch":
        ids = a.ids or list(mandirs.registry())
        return {i: _c.rel(mandirs.photo(i)) for i in ids}
    if a.cmd == "add-view":
        return mandirs.add_view(a.id, a.view, Path(a.file), a.symmetric, a.white_bg, a.source or "")
    if a.cmd == "silhouette":
        return {"silhouette": _c.rel(mandirs.silhouette(a.id, a.view))}
    return mandirs.list_all()


def cmd_env(a):
    from bapsla import genart
    if a.cmd == "generate":
        return genart.generate(a.id, a.kind, a.prompt, a.shape)
    if a.cmd == "approve":
        return genart.approve(a.id, a.by or "")
    return genart.list_assets(approved_only=a.approved)


def cmd_motifs(a):
    from bapsla import concept
    lib = concept.library()
    if a.colours:
        return lib["colours"]
    if a.ideas:
        return lib["ideas"]
    if a.words:
        sug = concept.suggest(a.words, limit=10)
        ideas = {i["id"]: i for i in lib["ideas"]}
        return {"motifs": {k: lib["motifs"][k] for k in sug["motifs"]}, "ideas": [ideas[k] for k in sug["ideas"]]}
    return {k: f"{v['name']} — {v['meaning']}" for k, v in lib["motifs"].items()}


def cmd_ornaments(a):
    from bapsla import ornaments
    return ornaments.generate()


def cmd_doctor(a):
    import importlib.util
    from bapsla import render
    checks = {}
    try:
        checks["chrome"] = render.chrome_path()
    except RuntimeError as e:
        checks["chrome"] = f"MISSING: {e}"
    checks["opencv"] = bool(importlib.util.find_spec("cv2"))
    checks["fonts"] = sorted(p.name for p in (config.ASSETS / "fonts").glob("*.ttf"))
    checks["ornaments"] = sorted(p.name for p in (config.ASSETS / "ornaments").glob("*.svg"))
    checks["library_db"] = config.LIBRARY_DB.exists()
    checks["layouts"] = list(render.layouts())
    return checks


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="bapsla", description="BAPS event screen design toolkit")
    p.add_argument("--json", action="store_true", help="machine-readable output")
    p.add_argument("--offline", dest="offline_flag", action="store_true",
                   help="no network: use only the local library, cached scripture/kirtan/calendar and bundled assets")
    sub = p.add_subparsers(dest="group", required=True)

    sub.add_parser("screens", help="list screen formats and venues")
    sub.add_parser("ornaments", help="regenerate SVG ornaments")
    sub.add_parser("doctor", help="check the toolchain")

    lib = sub.add_parser("library", help="BAPS vicharan image library").add_subparsers(dest="cmd", required=True)
    s = lib.add_parser("sync", help="index + download vicharan galleries")
    s.add_argument("--days", type=int, default=7)
    s.add_argument("--since"); s.add_argument("--until")
    s.add_argument("--no-download", action="store_true"); s.add_argument("--no-analyze", action="store_true")
    s.add_argument("--refresh-index", action="store_true", help="ignore cached month listings")
    s = lib.add_parser("search", help="ranked search")
    for f in ("subject", "scene", "text", "orientation", "since", "until", "festival"):
        s.add_argument(f"--{f}")
    s.add_argument("--exclude", action="append", help="exclude subject (repeatable)")
    s.add_argument("--faces", action="store_true", help="only photos with detected faces")
    s.add_argument("--limit", type=int, default=12)
    lib.add_parser("show").add_argument("media_id")
    lib.add_parser("fetch", help="download full-size + make render-ready copy").add_argument("media_id")
    lib.add_parser("stats"); lib.add_parser("retag")
    lib.add_parser("reanalyze", help="re-run face/quality analysis for all downloaded photos")

    con = sub.add_parser("content", help="anirdesh.com scripture").add_subparsers(dest="cmd", required=True)
    s = con.add_parser("vato"); s.add_argument("prakaran", type=int); s.add_argument("number", type=int)
    s.add_argument("--refresh", action="store_true")
    s = con.add_parser("vachanamrut"); s.add_argument("number", type=int); s.add_argument("--refresh", action="store_true")
    s.add_argument("--quote", action="store_true", help="pick a complete paragraph that fits a screen")
    s.add_argument("--lang", choices=["en", "gu"], default="en")
    s.add_argument("--para-en", type=int); s.add_argument("--para-gu", type=int)
    s = con.add_parser("diksha", help="Satsang Diksha shlok (1-315)"); s.add_argument("number", type=int)
    s.add_argument("--refresh", action="store_true")
    con.add_parser("sites", help="all anirdesh.com sections and how they're supported")
    s = con.add_parser("pick-vato", help="pick a short complete Swamini Vat")
    s.add_argument("--seed", type=int); s.add_argument("--max-en", type=int, default=260)
    con.add_parser("search").add_argument("query")
    s = con.add_parser("kirtan", help="kirtan lyrics from anirdesh (part.number, e.g. 1.1)")
    s.add_argument("ref"); s.add_argument("--refresh", action="store_true")

    des = sub.add_parser("design", help="screen set design").add_subparsers(dest="cmd", required=True)
    des.add_parser("layouts"); des.add_parser("list")
    for name in ("new", "auto"):
        s = des.add_parser(name, help="create spec" + (" and render" if name == "auto" else ""))
        s.add_argument("--title", required=True); s.add_argument("--title-gu"); s.add_argument("--subtitle")
        s.add_argument("--date", help="YYYY-MM-DD"); s.add_argument("--venue"); s.add_argument("--palette")
        s.add_argument("--festival"); s.add_argument("--id")
        s.add_argument("--left"); s.add_argument("--center"); s.add_argument("--right")
        s.add_argument("--quote", help="vato:<prakaran>.<n> | vachanamrut:<n> | diksha:<n>")
        s.add_argument("--schedule", action="append", help='"6:00 PM|Dhun & Prarthana" (repeatable)')
        if name == "auto":
            s.add_argument("--draft", action="store_true", help="use web-size images (fast preview)")
    s = des.add_parser("render"); s.add_argument("design_id"); s.add_argument("--draft", action="store_true")
    s.add_argument("--animate", action="store_true", help="also render the centre as looping MP4 + GIF")
    des.add_parser("qa").add_argument("design_id")
    des.add_parser("concept", help="scaffold/check designs/<id>/concept.md (the thinking before the design)"
                   ).add_argument("design_id")
    mdr = sub.add_parser("mandir", help="real BAPS mandirs (config/mandirs.json, from baps.org Global Network)"
                         ).add_subparsers(dest="cmd", required=True)
    mdr.add_parser("list")
    mdr.add_parser("fetch").add_argument("ids", nargs="*")
    s = mdr.add_parser("add-view", help="register another verified photo of a mandir (e.g. front elevation)")
    s.add_argument("id"); s.add_argument("view"); s.add_argument("file")
    s.add_argument("--symmetric", action="store_true", help="the view is a frontal, symmetric elevation")
    s.add_argument("--white-bg", action="store_true", help="cut-out photo on a plain white background")
    s.add_argument("--source", help="where the photo came from")
    s = mdr.add_parser("silhouette", help="roofline silhouette traced from the real photo")
    s.add_argument("id"); s.add_argument("--view", help="another verified view, e.g. front")
    env = sub.add_parser("env", help="AI-generated ENVIRONMENT assets (skies, textures, pattern grounds) — never "
                         "likenesses; needs OPENAI_API_KEY").add_subparsers(dest="cmd", required=True)
    s = env.add_parser("generate"); s.add_argument("id"); s.add_argument("--prompt", required=True)
    s.add_argument("--kind", required=True, choices=["sky", "clouds", "water", "texture", "pattern-ground",
                                                     "ornament-study", "light"])
    s.add_argument("--shape", default="landscape", choices=["landscape", "square", "portrait"])
    s = env.add_parser("approve"); s.add_argument("id"); s.add_argument("--by")
    env.add_parser("list").add_argument("--approved", action="store_true")
    s = sub.add_parser("motifs", help="creative objects, colour meanings and ideas (config/motifs.json)")
    s.add_argument("words", nargs="*", help="themes to match, e.g. diwali night darshan")
    s.add_argument("--ideas", action="store_true", help="list creative ideas only")
    s.add_argument("--colours", action="store_true", help="list colour meanings only")

    mk = sub.add_parser("make", help="create (and render) screen sets: one command per design category")
    mks = mk.add_subparsers(dest="category", required=True)
    helps = {"sabha": "regular sabha / shibir (topic photo with --photo-query)",
             "kirtan": "kirtan aradhana (dark band for musicians; --lyrics for live lyric slides)",
             "pravachan": "katha / pravachan: dark mid-centre bottom for the seated speaker + telecast",
             "festival": "utsav set — creative per-festival format, real past celebration photos, calendar tithi",
             "murti": "today's LA murti darshan in the Sinhasan_Stars arches",
             "murti-classic": "murti darshan in generated singhasans",
             "generic": "BAPS organisation artwork background",
             "professional": "professional event in a brand system (BAPS Charities default) + slide backgrounds",
             "ravi-sabha": "the whole weekly Ravi Sabha pack (today if Sat/Sun, else next Sunday)",
             "program": "any program pack from config/programs.json"}
    for cat, h in helps.items():
        s = mks.add_parser(cat, help=h)
        s.add_argument("--date", help="YYYY-MM-DD"); s.add_argument("--palette")
        s.add_argument("--draft", action="store_true", help="fast preview with web-size photos")
        s.add_argument("--animate", action="store_true", help="also render the centre as a looping MP4 + GIF")
        s.add_argument("--sync", action="store_true", help="online: refresh vicharan / murti darshan first")
        if cat in ("ravi-sabha", "program"):
            if cat == "program":
                s.add_argument("program", help="program id from config/programs.json")
            s.add_argument("--cuesheet", help="Ontime URL (http://host:4001/cuesheet/) or exported rundown JSON")
            s.add_argument("--segment", action="append",
                           help='"kind:topic" (kinds: pre, opening, katha, lecture, sabha, closing); '
                                'lecture@baps-professional:Topic to pick a brand')
            continue
        s.add_argument("--title"); s.add_argument("--title-gu"); s.add_argument("--subtitle")
        s.add_argument("--venue"); s.add_argument("--id")
        s.add_argument("--center", help="override centre layout"); s.add_argument("--side", help="override side layout")
        s.add_argument("--quote", help="vato:<prakaran>.<n> | vachanamrut:<n> | diksha:<n> (with --side side/quote)")
        s.add_argument("--background", help="background id (config/backgrounds.json)")
        s.add_argument("--photo-query", help="topic photo: search past vicharan captions, e.g. 'shibir'")
        s.add_argument("--image", help="library media_id or image file for the main photo slot")
        s.add_argument("--look", help="finishing look from config/looks.json (temple-glow, cinematic, festive-sparkle, "
                                      "soft-matte, moonlight, brand-clean, none)")
        s.add_argument("--telecast", type=int, metavar="PCT", help="keep bottom PCT%% of the centre dark")
        s.add_argument("--no-telecast", action="store_true")
        s.add_argument("--detail", action="store_true", help="add captions/dates/speaker (default: titles only)")
        s.add_argument("--show-date", action="store_true")
        s.add_argument("--spec-only", action="store_true", help="write spec.json without rendering")
        if cat == "kirtan":
            s.add_argument("--kirtan", help="anirdesh kirtan part.number, e.g. 1.1")
            s.add_argument("--lyrics", action="store_true", help="render one lyric slide per stanza")
            s.add_argument("--lyrics-file", help="UTF-8 text from the music team; blank line between stanzas")
            s.add_argument("--kirtan-title-gu"); s.add_argument("--poet-gu")
        if cat == "pravachan":
            s.add_argument("--topic"); s.add_argument("--topic-gu"); s.add_argument("--speaker", help="shown only with --detail")
            s.add_argument("--image-side", choices=["left", "right"], default="left")
            s.add_argument("--point", action="append", help="key point for the side topic card (repeatable)")
        if cat == "festival":
            s.add_argument("--festival", required=True, help="id from config/festivals.json")
            s.add_argument("--year", type=int)
        if cat in ("murti", "murti-classic"):
            s.add_argument("--mandir", default="los-angeles")
        if cat == "professional":
            s.add_argument("--brand", help="brand id from config/brands.json (default baps-charities)")

    fe = sub.add_parser("festival", help="festival data").add_subparsers(dest="cmd", required=True)
    fe.add_parser("list")
    s = fe.add_parser("dates", help="utsav calendar (anirdesh) for a year")
    s.add_argument("--year", type=int, default=date.today().year); s.add_argument("--all", action="store_true")
    s.add_argument("--refresh", action="store_true")
    fe.add_parser("next").add_argument("festival")
    s = fe.add_parser("research", help="pull past years' vicharan galleries of a festival")
    s.add_argument("festival"); s.add_argument("--years", type=int, nargs="+"); s.add_argument("--no-download", action="store_true")

    mu = sub.add_parser("murti", help="daily murti darshan").add_subparsers(dest="cmd", required=True)
    s = mu.add_parser("sync"); s.add_argument("--mandir", default="los-angeles"); s.add_argument("--days", type=int, default=1)
    s.add_argument("--date")
    mu.add_parser("list")

    bg = sub.add_parser("backgrounds", help="organisation artwork backgrounds").add_subparsers(dest="cmd", required=True)
    bg.add_parser("list")
    s = bg.add_parser("add"); s.add_argument("file"); s.add_argument("--id", required=True); s.add_argument("--label")
    s.add_argument("--palette"); s.add_argument("--subject", action="append"); s.add_argument("--style", default="glass",
                                                                                        choices=["glass", "clear"])

    s = sub.add_parser("plan", help="coordinator: turn a plain-language request into a plan of screen sets")
    s.add_argument("request", nargs="+")
    s = sub.add_parser("run", help="coordinator: plan + render everything in a plain-language request")
    s.add_argument("request", nargs="*"); s.add_argument("--plan", help="run a saved/edited plan JSON")
    s.add_argument("--draft", action="store_true")
    sub.add_parser("deliver", help="zip screens, slides, PSDs, profiles, motion + manifest").add_argument("design_id")
    lk = sub.add_parser("look", help="finishing looks (adjustment-layer stacks)").add_subparsers(dest="cmd", required=True)
    lk.add_parser("list")
    s = lk.add_parser("apply"); s.add_argument("design_id"); s.add_argument("look")

    his = sub.add_parser("history", help="recorded history").add_subparsers(dest="cmd", required=True)
    s = his.add_parser("show"); s.add_argument("--stream", choices=history.STREAMS)
    s.add_argument("--limit", type=int, default=20); s.add_argument("--action"); s.add_argument("--contains")
    s = his.add_parser("log"); s.add_argument("stream", choices=history.STREAMS); s.add_argument("action")
    s.add_argument("--data", help="JSON object")

    res = sub.add_parser("research", help="curated local research links").add_subparsers(dest="cmd", required=True)
    s = res.add_parser("add"); s.add_argument("url"); s.add_argument("--title", required=True)
    s.add_argument("--tag", action="append"); s.add_argument("--notes")
    s = res.add_parser("search"); s.add_argument("query", nargs="?", default="")
    return p


def main(argv: list[str] | None = None) -> int:
    a = build_parser().parse_args(argv)
    from bapsla import net
    if a.offline_flag:
        net.set_offline(True)
    handlers = {"screens": cmd_screens, "library": cmd_library, "content": cmd_content, "design": cmd_design,
                "history": cmd_history, "ornaments": cmd_ornaments, "doctor": cmd_doctor, "make": cmd_make,
                "festival": cmd_festival, "murti": cmd_murti, "backgrounds": cmd_backgrounds, "plan": cmd_plan,
                "run": cmd_run, "deliver": cmd_deliver, "look": cmd_look, "research": cmd_research,
                "motifs": cmd_motifs, "env": cmd_env,
                "mandir": cmd_mandir}
    try:
        _out(handlers[a.group](a), a.json)
    except (KeyError, ValueError, LookupError, RuntimeError, FileNotFoundError, OSError) as e:
        if a.json:
            print(json.dumps({"error": str(e), "type": type(e).__name__}))
        else:
            print(f"error: {e}", file=sys.stderr)
        return 1
    return 0
