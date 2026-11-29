# Concept — Satsang Sabha ("Mandir in the Light", modern architectural)

Design `sample-modern-architectural` · 2026-11-27 · category `sabha` · palette `suvarna-ink` · layouts centre
`center/modern-architectural`, sides `side/modern-editorial`.

## 1. Intent
A modern, architectural centre screen that still shows nothing but truth. In two seconds a devotee should see
**Thakorji** first, then **our own mandir** in daylight (BAPS Shri Swaminarayan Mandir, Los Angeles, the real
building where this sabha's murtis are installed), and then **Swamishri**, who blessed it. Modernity lives in the grid,
the space and the type, never in the subject.

## 2. Name of the look
**Mandir in the Light**: a Swiss-grid triptych of three photographs on warm-black lacquer.

## 3. Thought behind every colour
Palette `suvarna-ink`.
- `bg1` #0b0908 / `bg2` #1c1511: warm black. It works like a gallery wall: the frame disappears so the three
  photographs read as windows. Kept above the LED floor.
- `accent` #d9aa4e / `accent2` #f7e4b5: gold, used only as 3 px keylines and the title. A modern grid needs one
  accent, and gold is the sinhasan's metal.
- `text` #f8f1e4: ivory, never pure white.
- All other colour belongs to the photographs: the mandir's pink sandstone and Californian sky, Thakorji's shangar
  and Swamishri's bhagwa. None of them is tinted.

## 4. Objects and motifs (and why)
- **Real mandir**: `{"mandir": "los-angeles"}`, the official photograph from the BAPS Global Network page
  (https://www.baps.org/losangeles/home). It shows the true shikhars, domes, dhajas and steps. It is cropped and
  sized only, never retouched, and named on screen.
- **Three equal-height panels** with 32 px gutters and gold 3 px keylines. This is the architecture of the screen
  itself: modern framing instead of ornament.
- **Graduated sky** (a graduated-ND-style darkening of the open sky only, top right) so the title reads. The
  building is untouched.
- Removed: the previous hand-drawn "temple" silhouette (an invented building) and the decorative arches.

## 5. Creative idea
`darshan-window` re-imagined for a modern grid. **The one memorable thing:** the real mandir, wide and luminous,
between the two darshans, with the sabha's name written into its open sky.

## 6. Composition, depth and light
- Grid: margins 56 px, gutters 32 px. Thakorji 500 × 656 | mandir 1424 × 656 | Swamishri 460 × 656. The murti panel
  is wider than the guru panel (QA `murti-scale`).
- Depth: lacquer ground (back) → panels with soft shadow (front). Each photograph carries its own natural light;
  no extra glow is placed over the photos.
- Eye path: Thakorji (left, brightest colour) → mandir → title in the sky → Swamishri.
- Kept empty: the gutters and margins. No ornament anywhere.

## 7. Typography
"સત્સંગ સભા" in Noto Serif Gujarati 800 in the mandir's sky, right-aligned. "SATSANG SABHA" in Montserrat caps,
tracked .3em, with the date below. The mandir's full name runs in small tracked caps along the panel's bottom edge.
Not on screen: taglines, schedule.

## 8. References consulted
- BAPS Global Network (https://www.baps.org/Global-Network.aspx) and the official Los Angeles mandir page: the
  photograph and the mandir's correct name.
- Swiss / International Typographic Style (grid discipline). Canva Design School: framing, negative space,
  hierarchy.
- Team rule (Nov 2026): "modern" may change the design, never the mandir, the murti, the guru, the sampradaya
  facts or the scripture.

## 9. Rejected ideas
- **Invented flat "temple" pediment silhouette**: it is not a BAPS mandir. Replaced by the real one.
- **Duotone or line-art mandir**: it restyles a real sacred building. The photo is kept natural.
- **Swamishri panel equal to or wider than Thakorji's**: this broke the murti-scale rule in the previous version,
  where Thakorji was shown smaller.
- **Title over the mandir's facade or steps**: it would cover the building. Only the open sky carries text.

## 10. Faithfulness check
- Mandir shown: `los-angeles`, BAPS Shri Swaminarayan Mandir, Los Angeles (Chino Hills, CA). Official photo from
  https://www.baps.org/losangeles/home. Not altered.
- Murti / guru photos: Thakorji `md-43-20261120B` (LA mandir daily darshan); Swamishri `882044` (baps.org
  vicharan). Authentic and unretouched; the murti panel is larger than the guru panel.
- Text: "સત્સંગ સભા / Satsang Sabha" and the date. No scripture on this screen.
