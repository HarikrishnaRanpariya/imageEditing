"""Daily murti darshan from BAPS mandir pages (e.g. Los Angeles) into the photo library.

Page:   https://www.baps.org/Global-Network/<region>/<Mandir>/Murti-Darshan.aspx?date=YYYY-MM-DD
Images: /Data/Sites/1/Media/DailyMurtiDarshan/<mandirId>/<yyyy>/<yyyymmdd><Shrine>.JPG  (one size, ~570×900)
Each shrine (A, B, C, D…) is the same murti every day with that day's shangar — ideal for murti/singhasan screens.
"""
from __future__ import annotations

import html
import json
import re
from datetime import date, datetime, timedelta

from bapsla import history, library, net, tagger
from bapsla.config import rel, sources

_IMG = re.compile(r"<img src='([^']*DailyMurtiDarshan/(\d+)/\d{4}/(\d{8})([A-Z]?)\.[A-Za-z]+)' alt=\"([^\"]*)\"")


def mandirs() -> dict:
    return sources()["murti_darshan"]["mandirs"]


def parse_page(text: str) -> list[dict]:
    out, seen = [], set()
    for url, center, ymd, shrine, alt in _IMG.findall(text):
        if url in seen:
            continue
        seen.add(url)
        out.append({"url": url, "center_id": center, "date": f"{ymd[:4]}-{ymd[4:6]}-{ymd[6:]}",
                    "shrine": shrine or "A", "caption": html.unescape(alt).strip()})
    return out


def sync(mandir: str = "los-angeles", days: int = 1, on: str | None = None, log=print) -> dict:
    m = mandirs().get(mandir)
    if not m:
        raise KeyError(f"Unknown mandir '{mandir}'. Configure it in config/sources.json → murti_darshan.mandirs")
    end = date.fromisoformat(on) if on else date.today()
    dates = [end - timedelta(days=i) for i in range(days)]
    summary = {"mandir": mandir, "dates": [], "new_images": 0, "errors": []}
    with library.db() as con:
        for d in dates:
            url = f"{m['url']}?date={d.isoformat()}"
            try:
                items = parse_page(net.fetch_text(url, max_age_sec=None if d < date.today() else 3600))
            except Exception as e:
                summary["errors"].append(f"{d}: {e}")
                continue
            items = [i for i in items if i["date"] == d.isoformat()]  # page shows today's if a date is missing
            if not items:
                continue
            page_id = f"md-{mandir}-{d.isoformat()}"
            title = f"Murti Darshan, {m['label']} — {d.strftime('%d %B %Y')}"
            con.execute("INSERT OR REPLACE INTO pages VALUES (?,?,?,?,?,?,?,?,?,?)",
                        (page_id, url, d.isoformat(), title, m["label"], "", None, "[]", len(items),
                         datetime.now().isoformat(timespec="seconds")))
            for it in items:
                media_id = f"md-{it['center_id']}-{it['date'].replace('-', '')}{it['shrine']}"
                tags = sorted(set(tagger.tag_caption(it["caption"], "", "mahant-swami"))
                              | {"source:murti-darshan", f"shrine:{it['shrine']}", f"mandir:{mandir}",
                                 "subject:murti", "scene:shangar"})
                exists = con.execute("SELECT local_web FROM images WHERE media_id=?", (media_id,)).fetchone()
                local = exists["local_web"] if exists else None
                if not local:
                    try:
                        path = net.download(it["url"], library.LIBRARY_IMAGES / "murti" / mandir / d.strftime("%Y/%m")
                                            / f"{media_id}.jpg")
                        local = rel(path)
                    except Exception as e:
                        summary["errors"].append(f"{it['url']}: {e}")
                        continue
                    summary["new_images"] += 1
                con.execute(
                    "INSERT OR REPLACE INTO images (media_id, page_id, date, caption, web_url, full_url, gallery_id, tags,"
                    " local_web, local_render) VALUES (?,?,?,?,?,?,?,?,?,?)",
                    (media_id, page_id, it["date"], it["caption"], it["url"], it["url"], it["center_id"],
                     json.dumps(tags), local, local))  # single size: the download *is* the render copy
                library._store_analysis(con, media_id, library.LIBRARY.parent / local)
            con.commit()
            summary["dates"].append(d.isoformat())
            log(f"  {d}: {len(items)} murti darshan ({', '.join(i['shrine'] for i in items)})")
    history.record("library", "murti-sync", **summary)
    return summary
