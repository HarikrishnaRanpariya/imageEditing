---
name: anirdesh-scripture
description: Look up and place authentic BAPS scripture on screens — Swamini Vato, Vachanamrut (and pointers for Kirtan, Satsang Diksha, Jivan Charitra) from https://www.anirdesh.com — with exact references in Gujarati and English. Use when a screen needs a quote, a theme line for a sabha topic, or when the user names a vat/vachanamrut.
---

# Anirdesh Scripture

## Commands
```bash
scripts/bapsla --json content vato 1 25            # Swamini Vat 1.25 (GU + EN + topic + url), cached in content/vato/
scripts/bapsla --json content vachanamrut 1        # Vachanamrut #1 = Gadhada I-1 (title + paragraphs GU/EN)
scripts/bapsla --json content pick-vato --max-en 240   # a complete short vat that fits a side screen
scripts/bapsla --json content vachanamrut 1 --quote [--lang gu]   # one complete paragraph that fits a screen
scripts/bapsla --json content vachanamrut 1 --para-en 7 --para-gu 4  # bilingual, after checking the pair matches
scripts/bapsla --json content diksha 114           # Satsang Diksha shlok: Sanskrit + Gujarati + English
scripts/bapsla --json content kirtan 1.1           # kirtan lyrics by stanza (title, poet, raag)
scripts/bapsla --json content sites                # every anirdesh section and how it is supported
scripts/bapsla --json festival dates --year 2026   # utsav dates + tithi (anirdesh calendar)
scripts/bapsla --json content search "glory"       # search already-cached passages
```
In a design spec (right screen `side/quote`):
```jsonc
"quote": { "source": "vato", "prakaran": 1, "number": 25 }
"quote": { "source": "vachanamrut", "number": 1, "lang": "en" }            // auto: a complete paragraph
"quote": { "source": "vachanamrut", "number": 1, "para_en": 7, "para_gu": 4 }  // explicit matched pair
"quote": { "source": "diksha", "number": 114 }                             // add "show": "sanskrit" for the shlok
"quote": { "source": "custom", "ref": "Satsang Diksha 1", "text_gu": "…", "text_en": "…" }
```

## Site structure (learned)
- Swamini Vato: 7 prakarans; `vato/index.php?by=prakaran&prakaran=P&sortby=prakaran&beg=B&increment=10&lang=en`
  lists 10 vats; each has `div#vat_gu_k` + `div#vat_en_k`, topic and absolute number in `.vatinfo_*` ("(P/N)").
- Vachanamrut: `vachanamrut/index.php?format=en|gu&vachno=1..273`; `h3.pra_secno` = reference (Gadhada I-1),
  `h1.title_<lang>` = title, `p#vach-N-para-M` = paragraphs. **GU and EN paragraphs are not aligned** (e.g.
  Gadhada I-1 has 13 EN vs 8 GU), so bilingual quotes need explicit `para_en`/`para_gu` checked by a person.
- Satsang Diksha: `diksha/index.php?shlok=N` (10 per page); `p.shlok_gu` Sanskrit in Gujarati script,
  `p.meaning_gu`, `p.meaning_en`.
- Kirtan: JSON `kirtan/getkirtan.php?part=P&no=N` (title, writer, raag, `gujarati` with ꠶ stanza marks).
- Utsav calendar: `kirtan/utsav-dates.php?year=Y` (date, name, tithi) — the source for festival dates.
- Other sections (manual lookup): Yogi Gita, Jivan Charitra, Bhaktachintamani, Harililamrut, Gita, Bhagvat,
  Kavya, Akshar Amrutam, Karika (`content sites`). Copy text verbatim and use `"source": "custom"` with a precise `ref`.

## Rules
- Quote **verbatim** and show the reference. Gujarati and English must be the *same* passage — never trim them
  independently; if too long, choose another complete passage (`pick-vato`) or an exact sentence pair from a
  Vachanamrut (the translation is paragraph-aligned; pick matching sentences carefully).
- Side screen budget: EN ≤ ~260 chars, GU ≤ ~300 chars. Center screen: a single line (≤ 60 chars) or none.
- Match the sabha theme: e.g. mahima (glory), seva, samp-suhradbhav-ekta, nishchay, bhakti, satsang.
  Use `content search` over cached text, or fetch nearby prakaran pages.
- Every fetch/pick is recorded in `history/content.jsonl` for traceability.
