"""Scripture content from anirdesh.com (Swamini Vato, Vachanamrut) for on-screen quotes.

Fetched text is cached under content/<source>/ so designs are reproducible and
every quote is traceable to its exact reference.
"""
from __future__ import annotations

import html
import json
import re

from bapsla import history, net
from bapsla.config import CONTENT

VATO_URL = ("https://www.anirdesh.com/vato/index.php?by=prakaran&prakaran={p}&sortby=prakaran"
            "&beg={beg}&increment=10&lang=en")
VACH_URL = "https://www.anirdesh.com/vachanamrut/index.php?format={lang}&vachno={n}"

_GU_DIGITS = str.maketrans("૦૧૨૩૪૫૬૭૮૯", "0123456789")


def _clean(fragment: str) -> str:
    text = re.sub(r"<sup>.*?</sup>", "", fragment, flags=re.S)
    text = re.sub(r"<br\s*/?>", "\n", text)
    text = re.sub(r"<[^>]+>", "", text)
    return re.sub(r"[ \t]+", " ", html.unescape(text)).strip()


def _save(source: str, key: str, data: dict) -> dict:
    path = CONTENT / source / f"{key}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return data


def _cached(source: str, key: str) -> dict | None:
    path = CONTENT / source / f"{key}.json"
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def parse_vato_page(text: str, prakaran: int) -> list[dict]:
    out: dict[int, dict] = {}
    for lang in ("gu", "en"):
        pattern = (rf'<div class="vat_wrap" id="vat_{lang}_\d+">.*?<p class="text_{lang}">(.*?)</p>.*?'
                   rf'<div class="vatinfo_{lang}"><i>(.*?)</i>\s*/\s*<b>\((.*?)\)</b>')
        for body, topic, ref in re.findall(pattern, text, re.S):
            p_no, v_no = ref.translate(_GU_DIGITS).split("/")
            n = int(v_no)
            rec = out.setdefault(n, {"source": "swamini-vato", "prakaran": int(p_no), "number": n,
                                     "ref": f"Swamini Vat {int(p_no)}.{n}", "ref_gu": f"સ્વામીની વાત {ref}"})
            rec[f"text_{lang}"] = _clean(body)
            rec[f"topic_{lang}"] = _clean(topic)
    return [v for _, v in sorted(out.items()) if v["prakaran"] == prakaran]


def vato(prakaran: int, number: int, refresh: bool = False) -> dict:
    key = f"{prakaran}-{number}"
    if not refresh and (hit := _cached("vato", key)):
        return hit
    beg = ((number - 1) // 10) * 10 + 1
    url = VATO_URL.format(p=prakaran, beg=beg)
    found = None
    for rec in parse_vato_page(net.fetch_text(url, max_age_sec=None), prakaran):
        rec["url"] = url
        _save("vato", f"{rec['prakaran']}-{rec['number']}", rec)
        if rec["number"] == number:
            found = rec
    if not found:
        raise KeyError(f"Swamini Vat {prakaran}.{number} not found at {url}")
    history.record("content", "fetch", source="swamini-vato", ref=found["ref"], url=url)
    return found


def parse_vachanamrut(text: str, lang: str) -> dict:
    ref = re.search(r'<h3 class="pra_secno">\s*(.*?)\s*</h3>', text, re.S)
    title = re.search(rf'<h1 class="title_{lang}">(.*?)</h1>', text, re.S)
    paras = re.findall(r'<(?:p|cite) id="vach-\d+-para-\d+" class="[^"]*">(.*?)</(?:p|cite)>', text, re.S)
    return {"ref": _clean(ref.group(1)) if ref else "", "title": _clean(title.group(1)) if title else "",
            "paragraphs": [_clean(p) for p in paras]}


def vachanamrut(number: int, refresh: bool = False) -> dict:
    key = str(number)
    if not refresh and (hit := _cached("vachanamrut", key)):
        return hit
    rec: dict = {"source": "vachanamrut", "number": number}
    for lang in ("en", "gu"):
        url = VACH_URL.format(lang=lang, n=number)
        part = parse_vachanamrut(net.fetch_text(url, max_age_sec=None), lang)
        rec[f"url_{lang}"] = url
        rec[f"title_{lang}"] = part["title"]
        rec[f"paragraphs_{lang}"] = part["paragraphs"]
        if lang == "en":
            rec["ref"] = f"Vachanamrut {part['ref']}".strip()
        else:
            rec["ref_gu"] = f"વચનામૃત {part['ref']}".strip()
    _save("vachanamrut", key, rec)
    history.record("content", "fetch", source="vachanamrut", ref=rec["ref"], url=rec["url_en"])
    return rec


def excerpt(text: str, max_chars: int = 180) -> str:
    """Trim to whole sentences/clauses that fit a screen; never cut mid-word."""
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) <= max_chars:
        return text
    pieces = re.split(r"(?<=[.;!?।])\s+", text)
    out = ""
    for p in pieces:
        if len(out) + len(p) + 1 > max_chars:
            break
        out = f"{out} {p}".strip()
    if not out:
        out = text[:max_chars].rsplit(" ", 1)[0] + "…"
    return out


def pick_short_vato(seed: int, max_en: int = 260, max_gu: int = 300, tries: int = 4) -> dict:
    """Deterministically pick a complete (untrimmed) Swamini Vat short enough for a screen.

    Gujarati and English are never trimmed independently, so the translation always
    matches the original on screen.
    """
    prakaran = seed % 5 + 1
    page = (seed // 5) % 25
    for t in range(tries):
        beg = (page + t) * 10 + 1
        url = VATO_URL.format(p=prakaran, beg=beg)
        recs = parse_vato_page(net.fetch_text(url, max_age_sec=None), prakaran)
        fits = [r for r in recs if r.get("text_en") and r.get("text_gu")
                and len(r["text_en"]) <= max_en and len(r["text_gu"]) <= max_gu]
        for r in recs:
            r["url"] = url
            _save("vato", f"{r['prakaran']}-{r['number']}", r)
        if fits:
            choice = fits[seed % len(fits)]
            history.record("content", "pick", source="swamini-vato", ref=choice["ref"], seed=seed, url=url)
            return choice
    raise LookupError("No short Swamini Vat found; specify one explicitly")


def search_cached(query: str, limit: int = 10) -> list[dict]:
    q = query.lower()
    hits = []
    for path in sorted(CONTENT.glob("*/*.json")):
        raw = path.read_text(encoding="utf-8")
        if q in raw.lower():
            rec = json.loads(raw)
            hits.append({"ref": rec.get("ref"), "source": rec.get("source"), "file": str(path.relative_to(CONTENT))})
            if len(hits) >= limit:
                break
    return hits


# ---------------------------------------------------------------- kirtan (anirdesh JSON endpoint)

KIRTAN_JSON = "https://www.anirdesh.com/kirtan/getkirtan.php?part={part}&no={no}"
KIRTAN_PAGE = "https://www.anirdesh.com/kirtan/index.php?lang=gu&part={part}&no={no}"
_MARK = "\ua836"  # ꠶  stanza marker used by anirdesh ("…꠶ટેક" = refrain, "…꠶ ૧" = stanza 1)


def split_stanzas(text: str) -> list[dict]:
    """Split verbatim kirtan text into stanzas. Words are never changed; the ꠶ marker is turned into a
    separate `mark` (ટેક / stanza number) so it can be styled instead of printed as a glyph many fonts lack."""
    stanzas: list[dict] = []
    lines: list[dict] = []
    for raw in text.splitlines():
        if not raw.strip():
            continue
        indent = raw.startswith((" ", "\t", "\u2003"))
        line, mark = raw.strip(), ""
        if _MARK in line:
            line, _, mark = line.partition(_MARK)
            line, mark = line.rstrip(), mark.strip()
        lines.append({"text": line, "indent": indent})
        if mark:
            stanzas.append({"mark": mark, "lines": lines})
            lines = []
    if lines:
        stanzas.append({"mark": "", "lines": lines})
    return stanzas


def kirtan(part: int, no: int, refresh: bool = False) -> dict:
    key = f"{part}-{no}"
    if not refresh and (hit := _cached("kirtan", key)):
        return hit
    raw = json.loads(net.fetch_text(KIRTAN_JSON.format(part=part, no=no), max_age_sec=None))
    rec = {
        "source": "kirtan", "part": part, "number": no, "url": KIRTAN_PAGE.format(part=part, no=no),
        "title_gu": _clean(raw.get("title_gu") or ""), "title_en": _clean(raw.get("title_en") or ""),
        "poet_gu": _clean(raw.get("writer_gu") or ""), "poet_en": _clean(raw.get("writer_en") or ""),
        "raag_gu": raw.get("raags_gu") or "", "category_gu": raw.get("category_gu") or "",
        "text_gu": raw.get("gujarati") or "", "translit": raw.get("english") or "",
        "stanzas_gu": split_stanzas(raw.get("gujarati") or ""),
    }
    rec["ref"] = f"Kirtan {part}.{no} — {rec['poet_en']}".strip(" —")
    _save("kirtan", key, rec)
    history.record("content", "fetch", source="kirtan", ref=rec["ref"], title=rec["title_gu"], url=rec["url"])
    return rec


def kirtan_from_text(text: str, title_gu: str, poet_gu: str = "", ref: str = "") -> dict:
    """Lyrics supplied by the music team (blank line between stanzas)."""
    stanzas = []
    for block in re.split(r"\n\s*\n", text.strip()):
        lines = [{"text": ln.strip(), "indent": ln.startswith((" ", "\t"))} for ln in block.splitlines() if ln.strip()]
        if lines:
            stanzas.append({"mark": "", "lines": lines})
    return {"source": "kirtan-custom", "title_gu": title_gu, "poet_gu": poet_gu, "ref": ref or title_gu,
            "stanzas_gu": stanzas}


# ---------------------------------------------------------------- utsav calendar (anirdesh)

UTSAV_URL = "https://www.anirdesh.com/kirtan/utsav-dates.php?year={year}"
_UTSAV_ROW = re.compile(
    r'<time datetime="([\d-]+)">.*?<span class="calendar-gu text_gu" lang="gu">(.*?)</span>'
    r'<span class="calendar-en">(.*?)</span>.*?<span class="calendar-gu text_gu" lang="gu">(.*?)</span>'
    r'<span class="calendar-en">(.*?)</span>', re.S)


def parse_utsav_calendar(text: str) -> list[dict]:
    return [{"date": d, "name_gu": _clean(ngu), "name_en": _clean(nen), "tithi_gu": _clean(tgu), "tithi_en": _clean(ten)}
            for d, ngu, nen, tgu, ten in _UTSAV_ROW.findall(text)]


def utsav_calendar(year: int, refresh: bool = False) -> list[dict]:
    key = str(year)
    if not refresh and (hit := _cached("utsav", key)):
        return hit["events"]
    rows = parse_utsav_calendar(net.fetch_text(UTSAV_URL.format(year=year), max_age_sec=30 * 86400))
    _save("utsav", key, {"source": "anirdesh-utsav-calendar", "year": year, "url": UTSAV_URL.format(year=year),
                         "events": rows})
    history.record("content", "fetch", source="utsav-calendar", year=year, events=len(rows))
    return rows


# ---------------------------------------------------------------- Satsang Diksha (anirdesh /diksha/)

DIKSHA_URL = "https://www.anirdesh.com/diksha/index.php?shlok={beg}"
_DIKSHA_WRAP = re.compile(r'<div class="shloks_wrap" id="shlok_wrap_(\d+)"\s*>(.*?)(?=<div class="shloks_wrap"|<div id="pagination|</body>)',
                          re.S)


def parse_diksha_page(text: str) -> list[dict]:
    out = []
    for num, block in _DIKSHA_WRAP.findall(text):
        def lines(cls: str) -> list[str]:
            return [_clean(x) for x in re.findall(rf'<p class="{cls}">(.*?)</p>', block, re.S)]
        rec = {"source": "satsang-diksha", "number": int(num), "ref": f"Satsang Diksha {num}",
               "ref_gu": f"સત્સંગદીક્ષા {num}", "sanskrit": lines("shlok_hi"), "sanskrit_gu": lines("shlok_gu"),
               "text_gu": " ".join(lines("meaning_gu")), "text_en": " ".join(lines("meaning_en"))}
        if rec["text_en"] or rec["sanskrit_gu"]:
            out.append(rec)
    return out


def diksha(number: int, refresh: bool = False) -> dict:
    key = str(number)
    if not refresh and (hit := _cached("diksha", key)):
        return hit
    beg = ((number - 1) // 10) * 10 + 1
    url = DIKSHA_URL.format(beg=beg)
    found = None
    for rec in parse_diksha_page(net.fetch_text(url, max_age_sec=None)):
        rec["url"] = url
        _save("diksha", str(rec["number"]), rec)
        if rec["number"] == number:
            found = rec
    if not found:
        raise KeyError(f"Satsang Diksha {number} not found at {url}")
    history.record("content", "fetch", source="satsang-diksha", ref=found["ref"], url=url)
    return found


# ---------------------------------------------------------------- Vachanamrut: whole paragraphs

def vachanamrut_quote(number: int, lang: str = "en", para_en: int | None = None, para_gu: int | None = None,
                      max_chars: int = 300) -> dict:
    """A complete, verbatim Vachanamrut paragraph for a screen.

    anirdesh paragraphs are NOT aligned across languages (e.g. Gadhada I-1 has 13 EN and 8 GU paragraphs), so a
    bilingual quote is only built when both paragraph indexes are given explicitly (after a human checked they
    match). Otherwise one language is shown with its exact reference.
    """
    rec = vachanamrut(number)
    en, gu = rec.get("paragraphs_en", []), rec.get("paragraphs_gu", [])
    out = {"source": "vachanamrut", "number": number, "ref": rec["ref"], "ref_gu": rec.get("ref_gu", ""),
           "url": rec.get("url_en"), "text_en": "", "text_gu": ""}
    if para_en is not None or para_gu is not None:
        if para_en is not None:
            out["text_en"] = en[para_en]
        if para_gu is not None:
            out["text_gu"] = gu[para_gu]
        out.update(para_en=para_en, para_gu=para_gu)
        return out
    paras = en if lang == "en" else gu
    fits = [(i, t) for i, t in enumerate(paras) if i > 0 and 40 <= len(t) <= max_chars
            and not t.startswith(("On the ", "Samvat"))]
    if not fits:
        raise LookupError(f"{rec['ref']}: no complete paragraph <= {max_chars} chars; choose with --para-en/--para-gu")
    i, t = max(fits, key=lambda x: len(x[1]))
    out[f"text_{lang}"] = t
    out[f"para_{lang}"] = i
    return out


# ---------------------------------------------------------------- registry of anirdesh sections

def anirdesh_sites() -> dict:
    from bapsla.config import sources
    return sources()["anirdesh"].get("sites", {})
