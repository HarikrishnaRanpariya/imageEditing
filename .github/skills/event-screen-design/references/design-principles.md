# Design principles for sabha screens

Distilled from graphic-design fundamentals (Gestalt, visual hierarchy, Müller-Brockmann grids, Bringhurst on
type, Albers on colour), signage/legibility practice, and live-event LED/projection practice, adapted to BAPS
devotional context.

## 1. Composition
- **Hierarchy in three levels**: (1) murti / Swamishri, (2) event title, (3) supporting text. If two things compete
  for level 1, remove or shrink one.
- **Rule of thirds & golden section**: on 1900×1080 place a face near a third-line intersection
  (x≈633 or 1267, y≈360). On the 10:3 center screen the canvas is effectively *three panels* — use symmetric
  left/right weights with the title in the middle third (darshan-trio) or a 40/60 split (hero-panorama).
- **Symmetry signals reverence**: temple architecture is bilaterally symmetric; symmetric layouts read as sacred and
  calm. Use asymmetry only for a dynamic hero photo.
- **Gaze direction**: if Swamishri faces left, put him on the right side of the composition so he looks *into* the
  screen, toward the title/murti (layout swap via `mirror`, never by flipping the photo).
- **Breathing room**: ≥ 5% safe margin; generous space around the title. Clutter reduces perceived sanctity.
- **Gestalt**: group related text (title + subtitle) by proximity; separate groups with an ornamental divider rather
  than lines/boxes.

## 2. Distance viewing (legibility maths)
- Rule of thumb from signage: **1 inch of capital height per 10 ft** of viewing distance for comfortable reading
  (≈ 25 mm per 3 m); 1 inch per 25–30 ft is the absolute minimum.
- Convert with the screen's physical height: `px_needed = cap_height_in / screen_height_in * screen_px_height`.
  Example: center screen 768 px tall shown 6 ft (72 in) high, back row 80 ft → 8 in cap height → 8/72·768 ≈ **85 px
  cap height** → ~120 px font size for the title. Side screen 1080 px shown 7 ft high, 60 ft → 6/84·1080 ≈ 77 px caps.
- `min_text_px` in `config/screens.json` is the floor; prefer 1.5–2× it for anything people must read.
- Cap line length at ~45–60 characters; Gujarati needs ~15% more line height (matras above/below).
- Avoid ALL CAPS for long text; small-caps/caps are fine for short titles (Cinzel is designed for caps).

## 3. Colour
- **Devotional palette families** (`config/themes/satsang.json`): kesari/saffron (tyag, sadhu), gold (divinity,
  festivity), maroon (formality), indigo (evening/night utsavs), ivory/cream (purity), emerald (spring, Fuldol).
- **60-30-10**: 60% deep background, 30% photo/mid tones, 10% gold accent.
- Gold text needs a dark ground: gold (#f6c453) on maroon (#5a0f0a) ≈ 8:1 ✓; gold on saffron (#e0781e) ≈ 1.9:1 ✗.
- Harmonise with the photo: the renderer extracts each photo's palette — pick a palette whose `bg2/bg3` is close to
  the photo's dominant warm/cool tone (e.g. indigo for night arti photos, kesari for daylight puja).
- Keep all screens of a set in **one palette**; vary only brightness, never hue family.

## 4. Typography
- English display: **Cinzel** (Roman inscriptional capitals — classical, timeless). English text: **Cormorant
  Garamond** (elegant, high contrast; use ≥ 40px on LED). Meta/date: **Montserrat** semibold, tracked +0.2em.
- Gujarati: **Noto Serif Gujarati** (body, extra-bold for titles), **Mogra** (decorative, sparingly for festive
  titles only). Sanskrit shlokas: **Noto Serif Devanagari**.
- Pairing rule: one display + one text face per screen, plus Gujarati. Never mix two decorative faces.
- Gujarati title above English title (Gujarati primary), English ~75% of Gujarati size.
- Letter-spacing: open up caps (+4–8%); never track Gujarati (breaks conjuncts).

## 5. Light, LED & projection
- LED walls: blacks are truly black, but large white/cream fields cause glare and wash out the stage; keep mean
  luminance ~0.15–0.55 (QA warns outside 0.06–0.75).
- Fine patterns (≤ 3px lines, small checkerboards) create moiré on camera/livestream — the jali texture is kept at
  7% opacity and 120px tile for that reason.
- Projection: contrast is lower; raise text size by 20% and avoid mid-grey text.
- Stage lighting is warm (3000–3200K): cool palettes look cooler on camera; warm palettes harmonise with the mancha.
- Brightness balance: all screens within ±0.3 mean luminance so the eye isn't pulled to one screen.

## 6. Photography handling
- Use focal points (faces) for cropping; keep the face at ~38% from the top of the box.
- Upscaling > 1.3× shows on 4m-wide screens; the final render uses full-size originals (≤3200px copies).
- Portrait photos on landscape screens: frame them (arch) with a blurred same-photo backdrop — never stretch or
  crop to a sliver.
- Don't grade/filter devotional photos beyond the subtle background blur/tint; vastra and murti colours must stay true.

## 7. Indian temple ornament vocabulary (use sparingly)
- **Arch (toran / mehrab with finial)** — frames murti and guru photos; signals sanctity.
- **Lotus (kamal) mandala** — purity; used as low-opacity watermark behind subjects.
- **Jali lattice** — mandir stone screens; ultra-subtle background texture.
- **Prabha / halo glow** — soft radial light behind murti/guru.
- **Plinth/pedestal bar** — grounds the arch, like a sinhasan.
- Ornament is the frame, never the subject: total ornament area < 15% and opacity ≤ 15% when behind content.

## 8. Triptych continuity
- Shared horizon: arches/plinths on all screens align to the same vertical rhythm.
- Matching corner/frame treatment on left and right screens.
- Left = darshan (Swamishri/Thakorji), right = message (quote/schedule) is the default reading order (left→right).

## 9. Stage system (kirtan · pravachan · sabha) — lessons from the "beginner" critique
One design family for everything performed in front of the centre screen, so a whole Ravi Sabha pack reads as
one production (broadcast-graphics practice: one grid, one light, one type system, only the content changes).
- **Grid**: margins 120–150 px; centre = three bays (image · speaker/telecast · title, or subject · title · subject).
  Text blocks align to a bay edge, never float.
- **Light, not shapes**: a single soft top beam + warm radial glows behind subjects; the bottom ~30–45% falls
  smoothly into a *designed* dark floor (gradient to pure near-black) instead of a hard black band or blob.
  Subjects dissolve into that floor, so chairs, tables and cut edges disappear.
- **Consistent scale**: every guru photo in a pack is placed by **head size** (`face_h`, fraction of box height)
  and **eye-line** (`face_y`) — not by "fit the box" — so successive kathas and paired subjects match, the way a
  retoucher matches heads across a series.
- **Subject integration**: hard cutouts only when the matting is clean (gate rejects thin attachments such as
  chair rails/frames); otherwise a **photo dissolve** (subject sharp, surroundings receding to transparent,
  feathered edges, face always inside the un-feathered zone). Never a pasted rectangle.
- **60/30/10**: palette base (bg1→bg3) 60%, subjects 30%, gold accent 10% (rules, eyebrow, Gujarati headline).
- **Type hierarchy**: Gujarati headline (gold, 130–150 px) → English companion (Cormorant, tracked caps or
  sentence case, accent2) → optional eyebrow/rule. English-only topics use a big Cormorant display title. Topic
  Gujarati comes only from the verified glossary (`config/glossary.json`) — never machine-translated.
- **Photo choice for stage heroes**: blessing / sabha moments; personal moments (tilak, meals, medical, writing,
  sanctifying produce) are excluded via `exclude_text`.
