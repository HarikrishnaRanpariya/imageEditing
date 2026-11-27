"""Scraper for https://www.baps.org/vicharan.aspx (daily darshan galleries)."""
from __future__ import annotations

import html
import re
from dataclasses import dataclass, field, asdict
from datetime import date, datetime

from bapsla import net
from bapsla.config import sources

MONTHS = {m: i for i, m in enumerate(
    ["january", "february", "march", "april", "may", "june", "july", "august",
     "september", "october", "november", "december"], start=1)}

# Brahmaswarup Pramukh Swami Maharaj's akshar-niwas was 13 Aug 2016; galleries
# after this date with "Swamishri" refer to Mahant Swami Maharaj.
GURU_TRANSITION = date(2016, 8, 13)

_IMG_RE = re.compile(
    r"<a id='(?:media_)?(\d+)'[^>]*?href=\s*'([^']+GalleryImages[^']+)'[^>]*>\s*"
    r"<img src=\"([^\"]+)\"\s+alt=\"([^\"]*)\"", re.S)
_VIDEO_RE = re.compile(r'hdfVideoId"\s+value="([^"]+)"')
_TITLE_RE = re.compile(r"<title>(.*?)</title>", re.S)
_OG_IMAGE_RE = re.compile(r'og:image"\s+content="([^"]+)"')
_SLUG_RE = re.compile(r"/Vicharan/(\d{4})/([^/]+?)-(\d+)\.aspx$", re.I)


@dataclass
class VicharanImage:
    media_id: str
    web_url: str
    full_url: str
    caption: str
    gallery_id: str


@dataclass
class VicharanPage:
    page_id: str
    url: str
    date: str
    title: str
    location: str
    guru: str
    og_image: str | None
    video_ids: list[str] = field(default_factory=list)
    images: list[VicharanImage] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)


def _abs(url: str) -> str:
    url = url.strip()
    return url if url.startswith("http") else sources()["baps_vicharan"]["base"] + url


def full_size_url(web_url: str) -> str:
    return re.sub(r"/webimages/", "/FullSizeImages/", web_url, flags=re.I)


def month_page_url(year: int, month: int) -> str:
    cfg = sources()["baps_vicharan"]
    tmpl = cfg["archive_month_url"] if year < cfg["mahant_swami_from_year"] else cfg["month_url"]
    return tmpl.format(year=year, month=month)


def list_day_pages(year: int, month: int, max_age_sec: float | None = 6 * 3600) -> list[str]:
    """All day-page URLs for a month (both archive and current pages for 2016)."""
    cfg = sources()["baps_vicharan"]
    urls = [month_page_url(year, month)]
    if year == cfg["archive_until_year"]:
        urls.append(cfg["month_url"].format(year=year, month=month))
    found: list[str] = []
    pat = re.compile(cfg["day_page_pattern"])
    for u in urls:
        text = net.fetch_text(u, max_age_sec=max_age_sec)
        for m in pat.findall(text):
            if f"/Vicharan/{year}/" in m and m not in found and _in_month(m, month):
                found.append(m)
    return found


def _in_month(url: str, month: int) -> bool:
    m = _SLUG_RE.search(url)
    if not m:
        return True
    words = [w.lower() for w in re.split(r"[-_]+", m.group(2))]
    return any(MONTHS.get(w) == month for w in words)


def parse_date(url: str, title: str) -> str:
    """ISO date of the (first) day covered by the page."""
    m = _SLUG_RE.search(url)
    candidates = []
    if m:
        candidates.append((m.group(1), m.group(2)))
    for text in candidates:
        year, slug = text
        parts = [p for p in re.split(r"[-_&\s]+", slug) if p]
        day = next((int(p) for p in parts if p.isdigit() and int(p) <= 31), 1)
        month = next((MONTHS[p.lower()] for p in parts if p.lower() in MONTHS), None)
        if month:
            return date(int(year), month, day).isoformat()
    t = re.search(r"(\d{1,2})\D+?([A-Za-z]+)\s+(\d{4})", title)
    if t and t.group(2).lower() in MONTHS:
        return date(int(t.group(3)), MONTHS[t.group(2).lower()], int(t.group(1))).isoformat()
    return datetime.now().date().isoformat()


def _guru_for(iso_date: str, title: str) -> str:
    t = title.lower()
    if "mahant swami" in t:
        return "mahant-swami"
    if "pramukh swami" in t:
        return "pramukh-swami"
    return "mahant-swami" if date.fromisoformat(iso_date) >= GURU_TRANSITION else "pramukh-swami"


def parse_day_page(url: str, text: str) -> VicharanPage:
    title_m = _TITLE_RE.search(text)
    title = html.unescape(re.sub(r"\s+", " ", title_m.group(1))).strip() if title_m else ""
    slug = _SLUG_RE.search(url)
    page_id = slug.group(3) if slug else re.sub(r"\W+", "", url)[-12:]
    iso = parse_date(url, title)
    location = ""
    if "," in title:
        after = title.split(" - ", 1)[-1]
        bits = [b.strip() for b in after.split(",")]
        location = ", ".join(b for b in bits if "vicharan" not in b.lower() and not re.search(r"\d{4}", b))
    images: dict[str, VicharanImage] = {}
    for media_id, href, src, alt in _IMG_RE.findall(text):
        web = _abs(src or href)
        if web in images:
            continue
        gal = re.search(r"GalleryImages/(\d+)/", web)
        images[web] = VicharanImage(
            media_id=media_id,
            web_url=web,
            full_url=full_size_url(web),
            caption=html.unescape(re.sub(r"\s+", " ", alt)).strip(),
            gallery_id=gal.group(1) if gal else "",
        )
    og = _OG_IMAGE_RE.search(text)
    videos = [v for v in _VIDEO_RE.findall(text) if v.strip()]
    return VicharanPage(
        page_id=page_id, url=url, date=iso, title=title, location=location,
        guru=_guru_for(iso, title), og_image=og.group(1) if og else None,
        video_ids=list(dict.fromkeys(videos)), images=list(images.values()),
    )


def fetch_day_page(url: str) -> VicharanPage:
    # Day pages are effectively immutable once published; cache for 30 days.
    return parse_day_page(url, net.fetch_text(url, max_age_sec=30 * 86400))
