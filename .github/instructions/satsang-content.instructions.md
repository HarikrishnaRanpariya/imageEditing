---
applyTo: "**"
description: "Devotional content and BAPS terminology rules for any text that may appear on screen"
---
# Satsang content & terminology

- Names and honorifics (use exactly; Gujarati in `config/themes/satsang.json`):
  Bhagwan Swaminarayan (Shriji Maharaj) · Aksharbrahma Gunatitanand Swami · Brahmaswarup Bhagatji Maharaj ·
  Brahmaswarup Shastriji Maharaj · Brahmaswarup Yogiji Maharaj · Brahmaswarup Pramukh Swami Maharaj ·
  Pragat Brahmaswarup Mahant Swami Maharaj ("Swamishri" for the present guru on captions).
- Organisation: BAPS Shri Swaminarayan Sanstha (Bochasanwasi Akshar Purushottam Swaminarayan Sanstha).
- Greeting / taglines: "જય સ્વામિનારાયણ" (Jay Swaminarayan), "॥ શ્રી સ્વામિનારાયણો વિજયતે ॥".
- Gujarati is primary on devotional titles; English is the companion line. Spell-check Gujarati carefully
  (matras, anusvara); prefer text copied from anirdesh.com / baps.org over hand-typed Gujarati.
- Scripture on screen must carry its reference ("Swamini Vat 1.25", "Vachanamrut Gadhada I-1") and be quoted
  verbatim. If a passage is too long, choose a different complete passage instead of cutting one.
- Festival/utsav names and dates: confirm with the user or the BAPS calendar (https://www.baps.org/Calendar.aspx);
  never guess tithi dates.
- Keep tone reverent: no slang, emojis, memes, or marketing hyperbole on devotional screens.

## "Modern" changes the design, never the faith
Whenever a brief asks for a modern / contemporary / minimal / architectural / editorial concept, only the **design
language** may change: layout and grid, typography, colour palette, light, texture, motion, framing geometry,
negative space. Never the content:
- **Mandirs are real.** Show a mandir only as its official photograph or a silhouette traced from it
  (`scripts/bapsla mandir list|fetch|silhouette`, `config/mandirs.json`, sourced from
  https://www.baps.org/Global-Network.aspx), named correctly (e.g. "BAPS Shri Swaminarayan Mandir, Los Angeles").
  Never invent, simplify into a different building, merge two mandirs, remove or add shikhars, domes, dhajas or
  kalash, or caption a generic ornament skyline as a particular mandir.
- **Murtis and gurus are untouched**: authentic photos only; no stylising, line-art, low-poly, silhouette, duotone or
  "minimal icon" versions of Bhagwan Swaminarayan, Akshar-Purushottam murtis, the Guru Parampara or any deity.
  The murti is never displayed smaller than a guru photo (QA `murti-scale`).
- **Sampradaya fundamentals stay exact**: names and honorifics, Guru Parampara order, Akshar-Purushottam murtis
  shown and labelled as installed, festival names and dates from the BAPS calendar, verbatim scripture with its
  reference, Gujarati spelled as published. Modern typography may restyle the letters, never the words.
- If a modern idea would need any of the above to change, drop the idea — record it under "Rejected ideas" in the
  design's `concept.md`.
