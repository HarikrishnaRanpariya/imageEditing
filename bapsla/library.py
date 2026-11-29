"""Local image library (SQLite index + downloaded images) built from BAPS vicharan pages."""
from __future__ import annotations

import json
import re
import sqlite3
from contextlib import contextmanager
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Iterator

from PIL import Image, ImageOps

from bapsla import analyze as analyzer
from bapsla import history, net, tagger, vicharan
from bapsla.config import LIBRARY, LIBRARY_DB, LIBRARY_IMAGES, rel

STICKY_TAG_PREFIXES = ("source:", "shrine:", "mandir:")
RENDER_MAX_PX = 3200  # long edge kept for render-ready derivatives of full-size photos
FALLBACKS: set[str] = set()  # media ids that fell back to web-size in this process (provenance for QA)

SCHEMA = """
CREATE TABLE IF NOT EXISTS pages (
  page_id TEXT PRIMARY KEY, url TEXT, date TEXT, title TEXT, location TEXT, guru TEXT,
  og_image TEXT, video_ids TEXT, image_count INTEGER, synced_at TEXT);
CREATE TABLE IF NOT EXISTS images (
  media_id TEXT PRIMARY KEY, page_id TEXT, date TEXT, caption TEXT, web_url TEXT, full_url TEXT,
  gallery_id TEXT, tags TEXT, local_web TEXT, local_render TEXT, width INTEGER, height INTEGER,
  full_width INTEGER, full_height INTEGER, orientation TEXT, brightness REAL, palette TEXT,
  faces TEXT, focal TEXT, sharpness REAL, analyzed_at TEXT);
CREATE TABLE IF NOT EXISTS usage (
  media_id TEXT, design_id TEXT, screen TEXT, slot TEXT, ts TEXT);
CREATE INDEX IF NOT EXISTS idx_images_date ON images(date);
CREATE INDEX IF NOT EXISTS idx_usage_media ON usage(media_id);
"""


@contextmanager
def db() -> Iterator[sqlite3.Connection]:
    LIBRARY.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(LIBRARY_DB)
    con.row_factory = sqlite3.Row
    con.executescript(SCHEMA)
    try:
        yield con
        con.commit()
    finally:
        con.close()


def _row(r: sqlite3.Row) -> dict:
    d = dict(r)
    for k in ("tags", "palette", "faces", "focal", "video_ids"):
        if k in d and isinstance(d[k], str):
            try:
                d[k] = json.loads(d[k])
            except json.JSONDecodeError:
                pass
    return d


def _months(start: date, end: date) -> list[tuple[int, int]]:
    out, y, m = [], start.year, start.month
    while (y, m) <= (end.year, end.month):
        out.append((y, m))
        y, m = (y + 1, 1) if m == 12 else (y, m + 1)
    return out


def _local_web_path(img: vicharan.VicharanImage, iso: str) -> Path:
    y, m, d = iso.split("-")
    ext = Path(img.web_url).suffix.lower() or ".jpg"
    return LIBRARY_IMAGES / y / m / d / f"{img.media_id}{ext}"


def upsert_page(con: sqlite3.Connection, page: vicharan.VicharanPage, download: bool, analyze: bool,
                log=lambda *_: None) -> int:
    now = datetime.now().isoformat(timespec="seconds")
    con.execute(
        "INSERT OR REPLACE INTO pages VALUES (?,?,?,?,?,?,?,?,?,?)",
        (page.page_id, page.url, page.date, page.title, page.location, page.guru, page.og_image,
         json.dumps(page.video_ids), len(page.images), now))
    new = 0
    for img in page.images:
        existing = con.execute("SELECT local_web, analyzed_at FROM images WHERE media_id=?",
                               (img.media_id,)).fetchone()
        tags = tagger.tag_caption(img.caption, page.title, page.guru)
        local = existing["local_web"] if existing else None
        if download and not local:
            try:
                local = rel(net.download(img.web_url, _local_web_path(img, page.date)))
            except Exception as e:  # keep indexing even if one image fails
                log(f"  ! download failed {img.web_url}: {e}")
        if existing:
            con.execute("UPDATE images SET caption=?, tags=?, local_web=?, page_id=?, date=? WHERE media_id=?",
                        (img.caption, json.dumps(tags), local, page.page_id, page.date, img.media_id))
        else:
            new += 1
            con.execute(
                "INSERT INTO images (media_id, page_id, date, caption, web_url, full_url, gallery_id, tags, local_web)"
                " VALUES (?,?,?,?,?,?,?,?,?)",
                (img.media_id, page.page_id, page.date, img.caption, img.web_url, img.full_url,
                 img.gallery_id, json.dumps(tags), local))
        if analyze and local and not (existing and existing["analyzed_at"]):
            _store_analysis(con, img.media_id, Path(LIBRARY.parent / local))
    return new


def _store_analysis(con: sqlite3.Connection, media_id: str, path: Path, full: bool = False) -> dict:
    a = analyzer.analyze(path)
    if full:
        con.execute("UPDATE images SET full_width=?, full_height=?, faces=?, focal=?, sharpness=? WHERE media_id=?",
                    (a["width"], a["height"], json.dumps(a["faces"]), json.dumps(a["focal"]), a["sharpness"],
                     media_id))
    else:
        con.execute(
            "UPDATE images SET width=?, height=?, orientation=?, brightness=?, palette=?, faces=?, focal=?,"
            " sharpness=?, analyzed_at=? WHERE media_id=?",
            (a["width"], a["height"], a["orientation"], a["brightness"], json.dumps(a["palette"]),
             json.dumps(a["faces"]), json.dumps(a["focal"]), a["sharpness"],
             datetime.now().isoformat(timespec="seconds"), media_id))
    return a


def sync(start: date, end: date, download: bool = True, analyze: bool = True,
         refresh_index: bool = False, log=print) -> dict:
    """Index (and optionally download/analyze) every vicharan day page in [start, end]."""
    summary = {"start": start.isoformat(), "end": end.isoformat(), "pages": 0, "new_images": 0,
               "skipped_pages": 0, "errors": []}
    with db() as con:
        for y, m in _months(start, end):
            age = 0 if refresh_index else (6 * 3600 if (y, m) >= (date.today().year, date.today().month) else None)
            try:
                urls = vicharan.list_day_pages(y, m, max_age_sec=age)
            except Exception as e:
                summary["errors"].append(f"{y}-{m:02d}: {e}")
                continue
            log(f"{y}-{m:02d}: {len(urls)} day pages")
            for url in urls:
                slug_date = vicharan.parse_date(url, "")
                if not (start.isoformat() <= slug_date <= end.isoformat()):
                    summary["skipped_pages"] += 1
                    continue
                try:
                    page = vicharan.fetch_day_page(url)
                except Exception as e:
                    summary["errors"].append(f"{url}: {e}")
                    continue
                if not (start.isoformat() <= page.date <= end.isoformat()):
                    summary["skipped_pages"] += 1
                    continue
                new = upsert_page(con, page, download, analyze, log)
                con.commit()
                summary["pages"] += 1
                summary["new_images"] += new
                log(f"  {page.date} {page.location or ''}: {len(page.images)} images ({new} new)")
    history.record("library", "sync", **summary)
    return summary


def sync_recent(days: int = 7, **kw) -> dict:
    end = date.today()
    return sync(end - timedelta(days=days), end, **kw)


def get(media_id: str) -> dict | None:
    with db() as con:
        r = con.execute("SELECT i.*, p.title AS page_title, p.location, p.url AS page_url, p.guru"
                        " FROM images i LEFT JOIN pages p USING(page_id) WHERE media_id=?", (media_id,)).fetchone()
        return _row(r) if r else None


def ensure_render_image(media_id: str, keep_original: bool = False) -> Path:
    """Download the full-size photo and keep a render-ready derivative (long edge <= RENDER_MAX_PX)."""
    rec = get(media_id)
    if not rec:
        raise KeyError(f"Unknown media id {media_id}")
    if rec.get("local_render") and (LIBRARY.parent / rec["local_render"]).exists():
        return LIBRARY.parent / rec["local_render"]
    y, m, d = rec["date"].split("-")
    out = LIBRARY / "render" / y / m / f"{media_id}.jpg"
    orig = LIBRARY / "full" / y / m / f"{media_id}{Path(rec['full_url']).suffix.lower() or '.jpg'}"
    try:
        net.download(rec["full_url"], orig)
        src = orig
        FALLBACKS.discard(media_id)
    except Exception:
        # Offline or full-size unavailable: use the web-size image for this render only. It is not cached as
        # the render copy, so the next online render still upgrades to the full-size original. The fallback is
        # recorded so QA can flag a "final" render that is not using the original.
        FALLBACKS.add(media_id)
        return LIBRARY.parent / rec["local_web"]
    from bapsla.colour import srgb_icc, to_srgb
    with Image.open(src) as im:
        im = to_srgb(ImageOps.exif_transpose(im))  # ICC → sRGB (colour-space conversion only, never a grade)
        im.thumbnail((RENDER_MAX_PX, RENDER_MAX_PX), Image.Resampling.LANCZOS)
        out.parent.mkdir(parents=True, exist_ok=True)
        # 4:4:4 chroma (no subsampling) so saffron/red vastra edges and jewellery stay crisp
        im.save(out, "JPEG", quality=95, subsampling=0, optimize=True, icc_profile=srgb_icc())
    if src == orig and not keep_original:
        orig.unlink(missing_ok=True)
    with db() as con:
        con.execute("UPDATE images SET local_render=? WHERE media_id=?", (rel(out), media_id))
        _store_analysis(con, media_id, out, full=True)
    return out


def record_usage(media_id: str, design_id: str, screen: str, slot: str) -> None:
    with db() as con:
        con.execute("INSERT INTO usage VALUES (?,?,?,?,?)",
                    (media_id, design_id, screen, slot, datetime.now().isoformat(timespec="seconds")))


def search(subject: str | None = None, scene: str | None = None, text: str | None = None,
           orientation: str | None = None, since: str | None = None, until: str | None = None,
           exclude_subjects: list[str] | None = None, festival: str | None = None,
           target_aspect: float | None = None, avoid_recent_days: int = 30,
           exclude_ids: list[str] | None = None, require_faces: bool = False, min_face_area: float = 0.0,
           tags: list[str] | None = None, latest: bool = False, max_faces: int | None = None,
           max_face_area: float = 0.0, exclude_text: list[str] | None = None, limit: int = 20) -> list[dict]:
    """Ranked search. Score favours subject match, recency, sharpness, faces, aspect fit, low reuse."""
    q = ("SELECT i.*, p.title AS page_title, p.location, p.guru, "
         "(SELECT COUNT(*) FROM usage u WHERE u.media_id=i.media_id) AS used_count, "
         "(SELECT MAX(ts) FROM usage u WHERE u.media_id=i.media_id) AS last_used "
         "FROM images i LEFT JOIN pages p USING(page_id) WHERE 1=1")
    args: list = []
    if subject:
        q += " AND i.tags LIKE ?"
        args.append(f'%"subject:{subject}"%')
    if scene:
        q += " AND i.tags LIKE ?"
        args.append(f'%"scene:{scene}"%')
    if festival:
        q += " AND i.tags LIKE ?"
        args.append(f'%"festival:{festival}"%')
    if text:
        q += " AND (i.caption LIKE ? OR p.title LIKE ? OR p.location LIKE ?)"
        args += [f"%{text}%"] * 3
    if orientation:
        q += " AND (i.orientation = ? OR i.orientation IS NULL)"  # NULL = indexed, not analysed yet
        args.append(orientation)
    if since:
        q += " AND i.date >= ?"
        args.append(since)
    if until:
        q += " AND i.date <= ?"
        args.append(until)
    for word in exclude_text or []:
        q += " AND COALESCE(i.caption, '') NOT LIKE ?"
        args.append(f"%{word}%")
    for ex in exclude_subjects or []:
        q += " AND i.tags NOT LIKE ?"
        args.append(f'%"subject:{ex}"%')
    for mid in exclude_ids or []:
        q += " AND i.media_id != ?"
        args.append(mid)
    for t in tags or []:
        q += " AND i.tags LIKE ?"
        args.append(f'%"{t}"%')
    if require_faces:
        q += " AND (i.faces IS NULL OR i.faces != '[]')"
    q += " ORDER BY i.date DESC LIMIT 2000"
    with db() as con:
        rows = [_row(r) for r in con.execute(q, args).fetchall()]
    if max_faces is not None:
        rows = [r for r in rows if r.get("faces") is None or len(r["faces"]) <= max_faces]
    if latest and rows:
        newest = max(r["date"] for r in rows if r.get("date"))
        rows = [r for r in rows if r.get("date") == newest]
    if min_face_area:
        rows = [r for r in rows if r.get("faces") is None
                or (r["faces"] and r["faces"][0][2] * r["faces"][0][3] >= min_face_area)]
    if max_face_area:  # keep mid-shots (head + shoulders + hands) rather than tight close-ups
        rows = [r for r in rows if not r.get("faces") or r["faces"][0][2] * r["faces"][0][3] <= max_face_area]
    from bapsla import config as _cfg
    lead_words = [w for w in _cfg.tags()["subjects"].get(subject or "", [])]
    if subject in tagger.GURU_IDS:
        lead_words.append("swamishri")
    today = date.today()
    cutoff = (datetime.now() - timedelta(days=avoid_recent_days)).isoformat()
    for r in rows:
        s = 0.0
        tags = r.get("tags") or []
        age = (today - date.fromisoformat(r["date"])).days if r.get("date") else 3650
        s += max(0.0, 3.0 - age / 30)  # recent darshan first (decays over ~3 months)
        sharp = r.get("sharpness") or 0
        s += min(sharp, 600) / 300      # up to +2
        faces = r.get("faces") or []
        if faces:
            s += 1.0 + min(faces[0][2] * faces[0][3] * 40, 2.0)  # bigger main face = clearer darshan
        cap = (r.get("caption") or "").lower()
        if lead_words and any(cap.startswith(w) or cap.startswith("shri " + w) or cap.startswith("param pujya")
                              for w in lead_words):
            s += 2.0  # the subject leads the caption -> subject of the photo, not background
        if subject and re.search(r"^(devotees|people|crowds?|haribhaktos?|volunteers)\b", cap):
            s -= 1.5
        if "quality:low-hero" in tags or "caption:none" in tags:
            s -= 2.0
        if target_aspect and r.get("width") and r.get("height"):
            ratio = (r["width"] / r["height"]) / target_aspect
            s -= abs(1 - min(ratio, 1 / ratio)) * 3  # penalise heavy crops
        if r.get("last_used") and r["last_used"] >= cutoff:
            s -= 4.0
        s -= 0.3 * (r.get("used_count") or 0)
        r["score"] = round(s, 3)
    rows.sort(key=lambda r: r["score"], reverse=True)
    return rows[:limit]


def reanalyze(log=lambda *_: None) -> int:
    """Re-run image analysis (faces, focal, sharpness, palette) for every downloaded photo."""
    with db() as con:
        rows = con.execute("SELECT media_id, local_web FROM images WHERE local_web IS NOT NULL").fetchall()
        for i, r in enumerate(rows, 1):
            path = LIBRARY.parent / r["local_web"]
            if path.exists():
                _store_analysis(con, r["media_id"], path)
            if i % 200 == 0:
                con.commit()
                log(f"  analysed {i}/{len(rows)}")
    history.record("library", "reanalyze", images=len(rows))
    return len(rows)


def festival_dates(years: list[int]) -> dict[str, str]:
    """{iso_date: festival_id} from the anirdesh utsav calendar (cached; skipped when offline and uncached)."""
    from datetime import timedelta
    from bapsla import config as _cfg, content
    names = {n.lower(): fid for fid, f in _cfg.festivals().items() for n in f.get("calendar_names", [])}
    offsets = {fid: f["offset_from"] for fid, f in _cfg.festivals().items() if f.get("offset_from")}
    out: dict[str, str] = {}
    for y in years:
        try:
            events = content.utsav_calendar(y)
        except Exception:
            continue
        for e in events:
            fid = names.get(e["name_en"].lower())
            if fid:
                out[e["date"]] = fid
            for ofid, spec in offsets.items():
                if e["name_en"].lower() == spec["name"].lower():
                    d = (date.fromisoformat(e["date"]) + timedelta(days=spec["days"])).isoformat()
                    out.setdefault(d, ofid)
    return out


def ensure_local(media_id: str) -> dict:
    """Download the web-size image and analyse it if the library only has its caption (index-only sync)."""
    rec = get(media_id)
    if not rec:
        raise KeyError(media_id)
    if rec.get("local_web") and (LIBRARY.parent / rec["local_web"]).exists() and rec.get("analyzed_at"):
        return rec
    y, m, d = rec["date"].split("-")
    ext = Path(rec["web_url"]).suffix.lower() or ".jpg"
    path = net.download(rec["web_url"], LIBRARY_IMAGES / y / m / d / f"{media_id}{ext}")
    with db() as con:
        con.execute("UPDATE images SET local_web=? WHERE media_id=?", (rel(path), media_id))
        _store_analysis(con, media_id, path)
    return get(media_id)


def download_dates(dates: list[str], log=print) -> int:
    """Download + analyse every indexed photo taken on the given dates (e.g. festival days)."""
    with db() as con:
        ids = [r[0] for r in con.execute(
            f"SELECT media_id FROM images WHERE local_web IS NULL AND date IN ({','.join('?' * len(dates))})", dates)]
    for i, mid in enumerate(ids, 1):
        try:
            ensure_local(mid)
        except Exception as e:
            log(f"  ! {mid}: {e}")
        if i % 100 == 0:
            log(f"  downloaded {i}/{len(ids)}")
    return len(ids)


def retag() -> int:
    with db() as con:
        years = sorted({int(r[0][:4]) for r in con.execute("SELECT DISTINCT date FROM pages") if r[0]})
    fdates = festival_dates(years)
    with db() as con:
        rows = con.execute("SELECT i.media_id, i.caption, p.title, p.guru FROM images i "
                           "LEFT JOIN pages p USING(page_id)").fetchall()
        for r in rows:
            tags = set(tagger.tag_caption(r["caption"] or "", r["title"] or "", r["guru"] or "mahant-swami"))
            old = json.loads(con.execute("SELECT tags FROM images WHERE media_id=?", (r["media_id"],)).fetchone()[0] or "[]")
            tags |= {t for t in old if t.startswith(STICKY_TAG_PREFIXES)}  # set by the source, not the caption
            if "source:murti-darshan" in tags:
                tags |= {"subject:murti", "scene:shangar"}
            date_ = con.execute("SELECT date FROM images WHERE media_id=?", (r["media_id"],)).fetchone()[0]
            if date_ in fdates:
                tags |= {f"festival:{fdates[date_]}", "scene:festival"}
            con.execute("UPDATE images SET tags=? WHERE media_id=?", (json.dumps(sorted(tags)), r["media_id"]))
    history.record("library", "retag", images=len(rows))
    return len(rows)


def stats() -> dict:
    with db() as con:
        one = lambda sql: con.execute(sql).fetchone()[0]  # noqa: E731
        tag_counts: dict[str, int] = {}
        for (t,) in con.execute("SELECT tags FROM images"):
            for tag in json.loads(t or "[]"):
                tag_counts[tag] = tag_counts.get(tag, 0) + 1
        return {
            "pages": one("SELECT COUNT(*) FROM pages"),
            "images": one("SELECT COUNT(*) FROM images"),
            "downloaded": one("SELECT COUNT(*) FROM images WHERE local_web IS NOT NULL"),
            "render_ready": one("SELECT COUNT(*) FROM images WHERE local_render IS NOT NULL"),
            "first_date": one("SELECT MIN(date) FROM pages"),
            "last_date": one("SELECT MAX(date) FROM pages"),
            "usage_records": one("SELECT COUNT(*) FROM usage"),
            "tags": dict(sorted(tag_counts.items(), key=lambda kv: -kv[1])),
        }
