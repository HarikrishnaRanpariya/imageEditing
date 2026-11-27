# Concept — Satsang Sabha ("Suvarna")

Design `sample-suvarna` · 2026-11-29 · category `sabha` · layouts center: `center/suvarna`

## 1. Intent
A quiet, dignified Sunday sabha. In the first two seconds a devotee should receive **two darshans** — Thakorji on
the left, Swamishri on the right — presented as equals of honour, with the sabha's name held between them like an
inscription. The mood is *stillness and reverence*, not festivity: the evening after a long week, coming home to
satsang.

## 2. Name of the look
**Gold leaf on ink** (સુવર્ણ — Suvarna).

## 3. Thought behind every colour
Palette `suvarna-ink` — gold leaf on warm black.
- `bg1` #0b0908 / `bg2` #1c1511 — *lacquer ink*, a warm black (never neutral 0,0,0): it recedes completely so the
  two darshans glow like lamps in a dark sanctum; warm so the gold feels lit by a diya, not by a cold screen. Kept
  above ~8/255 for the LED floor.
- `bg3` #4a3218 — the faint amber *breath* of light behind each window; it says "a lamp is lit here" without
  drawing a shape.
- `accent` #d9aa4e (gold mid) → `accent2` #f7e4b5 (gold highlight) — **gold = divinity and the sinhasan**; used as a
  *material* (gradient + keyline + glow), and only on the frames, the title and the horizon line — the one metal of
  the set.
- `text` #f8f1e4 — ivory, the marble of the murti; replaces pure white (no LED glare).
- The only saturated colours on screen are those **inside the darshan photos** (Thakorji's red/green shangar,
  Swamishri's bhagwa). The design deliberately owns no saturated colour so the darshan owns all of it.

## 4. Objects and motifs (and why)
- **Jharokha** ×2 (`ornaments.jharokha`) — the King's window of darshan. Using the *same* frame for Thakorji and
  Swamishri says both are darshan, mirrored about the axis. Kalash finial exactly on each window's axis.
- **Mandir silhouette** (`mandir-skyline.svg`, 16 % gold) on a **gilded horizon** — the mandir as the ground the
  sabha stands on; it sits on the centre axis under the title, low and quiet.
- **Gold dust** (SVG turbulence, masked away from photos) + **paper grain** — the tactile surface (Canva 2026
  "Texture Check"): the ground feels like lacquered paper, not a flat digital fill.
- Rejected: enso brush ring, leaf ornaments, pill frame (see §9).

## 5. Creative idea
`darshan-window` + `gold-leaf-on-ink`. **The one memorable thing:** two identical gilt windows glowing out of
darkness — a pair of lit jharokhas in a night wall. Everything else (type, mandir, dust) is quieter than them.

## 6. Composition, depth and light
- Strict bilateral symmetry about x = 1280: windows at 170 and 1990 (400×600), title, mandir and horizon centred.
- Depth: lacquer ground + grain (back) → backlight glow + mandir silhouette (middle) → windows and type (front),
  with drop shadow under each window so it stands off the wall.
- Light: one warm source *inside each window*; the inner vignette of each window darkens toward the frame, so the
  eye goes face → face → title. Eye path: Thakorji → Swamishri → Gujarati title → date.
- Empty: the upper corners and the band between title and windows stay empty (≈ 40 % calm space).

## 7. Typography
Gujarati title (display, gold gradient, 150 px) is primary; English "Satsang Sabha" in Cinzel caps tracked .32em
as the companion; date in tracked caps between two small gold diamonds; kicker "॥ શ્રી સ્વામિનારાયણો વિજયતે ॥"
between two gold bars. Not on screen: subtitle, schedule, taglines — the room already knows what sabha it is.

## 8. References consulted
- Canva Design School, 20 principles — framing, symmetry, negative space, depth.
- Canva Design Trends 2026 — "Texture Check" (tactile surfaces), "Explorecore" (calm, space to breathe).
- Jharokha (Rajput/Mughal architecture) — the window-of-darshan meaning.
- Practical Typography — 5–12 % tracking on caps only.
- Team feedback (history): "graphic objects on Swamishri side a complete mess"; murti never smaller than people.

## 9. Rejected ideas
- **Dry-brush enso ring around Swamishri** — competed with the face; two ornament families (brush + gilt) = clutter.
- **Pill frame for Thakorji + jharokha for Swamishri** — two frame families broke the pair; rubric "coherence" 3.
- **Left-aligned editorial title** — left a dead void before Swamishri; symmetric axis reads more reverent.
- **Thakorji close-up 882742** — the pagh touched the cusped arch (no headroom); replaced by the md-43-20261119B
  bust with headroom and the raised hand of blessing.
