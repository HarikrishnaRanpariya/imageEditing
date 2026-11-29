# Concept — Ravi Sabha ("Kamal Talai")

Design `sample-kamal-talai` · 2026-12-06 · category `sabha` · palette `night-indigo` · layouts centre
`center/kamal-talai`, sides `side/kamal-talai` (right = mirrored).

## 1. Intent
A Sunday evening sabha in early December: cool, still and luminous. In the first two seconds a devotee should feel
they have walked up to the mandir's **sanctum at night**: Thakorji glowing above a lotus pond, the pond itself
painted like the cloth that hangs behind Him. The second glance finds Swamishri lighting a diya, which is the only
real flame on the screen and the source of the warmth. The feeling to leave with is *stay untouched by the world,
like the lotus, and keep the lamp lit*.

## 2. Name of the look
**Kamal Talai** (કમળ તલાવડી, the lotus pond). A *modern pichwai*: the centre screen is the painted cloth that hangs
behind the deity, re-drawn as clean gold line-work for an LED wall.

## 3. Thought behind every colour
Palette `night-indigo`.
- `bg1` #070b26 → `bg2` #142060: **indigo-dyed cotton**, the traditional pichwai ground, and the night sky over the
  pond. Deep enough that the darshan glows; kept above about 8/255 so the LED never shows a dead black hole.
- `bg3` #2c3f99: the *water*. It is used only as a faint band at the foot of the screen where the lotuses root, so
  the bottom feels wet and reflective while the top stays sky.
- `accent` #f2c75c → `accent2` #e9efff: **gold leaf** (divinity, the sinhasan) for every lotus, frame and title.
  The gold is a material (dark → mid → highlight gradient), never a flat fill. Because accent2 is a cool white,
  the highlights turn slightly silver, like moonlight on gold, so it stays a night scene.
- `text` #f6f7ff: a cool ivory, the marble of the murti. It replaces pure white to avoid glare.
- The only warm, saturated colours belong to the **darshan photos**: Ghanshyam Maharaj's pink jama and teal pagh,
  Swamishri's bhagwa and the diya flames. The design owns no saturated colour, so the darshan owns all of it.

## 4. Objects and motifs (and why)
- **Lotus pond, kamal talai** (new generator `ornaments.kamal_talai`, file `kamal-talai.svg`). The lotus rises out
  of mud and water yet stays untouched (Gita 5.10). This is the satsangi's ideal of *nirlep* living in the world.
  Open flowers stand for the soul blossoming in darshan, and buds for those still on the way. Pads (seen in
  perspective as ellipses) form the "floor" of the pond. Stems curve like a pichwai brush stroke. It is drawn
  deterministically as a gold mask with three tonal depths: flowers, pads and stems.
- **Jharokha** ×2 (`ornaments.jharokha`), the window from which the King gives darshan. Thakorji's window is larger
  and centred on the axis. Swamishri's window is the same frame at 80 %, so the murti is never smaller than the
  guru's photo and one ornament family holds the set.
- **Pichwai border**: a ruled double gold keyline inset from the canvas edge (miniature-painting border), which
  turns the screen into a framed cloth. The lines are at least 3 px, so they don't shimmer on the LED.
- **Light from the diya**: one warm radial pool behind Thakorji, plus a smaller one rising from Swamishri's diya.
- Rejected for this set: mandir silhouette (it already carries the Suvarna set), peacocks and cows (too
  illustrative next to real darshan), and the jali texture (one pattern per screen is enough).

## 5. Creative idea
`modern-pichwai` + `light-from-within`. **The one memorable thing:** the darshan *emerges out of the lotus pond*.
Gold lotus stems rise from the water and part around Thakorji's window as if He were the flower of the pond. The
plants are tallest at the outer wings and lowest at the centre, so the whole pattern makes a V that points to Him.

## 6. Composition, depth and light
- **Grid, centre screen:** Thakorji on the axis (x = 1280); the title holds the left wing and Swamishri the right
  wing. This is asymmetric balance around a symmetric hero, with the title's visual weight answered by Swamishri's
  window. The window bottoms share one baseline (the pond's edge).
- **Grid, side screens:** the same darshan window in the left third and the title column on the right. The right
  screen is the mirror image, with photos and text never flipped.
- **Depth:** indigo sky (back) → water band + distant small lotuses at low opacity (far) → large lotuses in the
  wings (near) → jharokha windows with drop shadow (front). There is haze between the layers (far pond lotuses are
  dimmer).
- **Light:** one warm source per darshan, and all gold is brightest nearest the darshan, falling off toward the
  edges (a radial mask on the lotus layer). Eye path: Thakorji → Swamishri and the diya → Gujarati title → date.
- **Kept empty:** the sky above the wings and a clear pool behind the title (the pattern fades out there).

## 7. Typography
Gujarati "રવિ સભા" in the gold display face is primary. Below it, "Ravi Sabha" in Cinzel caps tracked about .3em,
then the date in tracked Montserrat caps between gold diamonds. The kicker "॥ શ્રી સ્વામિનારાયણો વિજયતે ॥" sits
between gold bars. Left-aligned to the wing's grid line so it reads as an inscription on the cloth. Kept off screen:
schedule, speakers and taglines.

## 8. References consulted
- Google Images, "kamal talai pichwai painting lotus pond gold": gold lotuses on indigo, rhythmic upright stems,
  pads as ellipses and a ruled border. I took the *structure* (rising stems, three tones, border), not any
  artwork.
- Pichwai (Wikipedia): cloths hung behind the deity and changed with the season. That makes this the
  "winter-night cloth".
- Canva Design School: framing, repetition, direction (stems as leading lines to the hero), depth and negative
  space.
- Canva Design Trends 2026: *Texture Check* (a fine paper grain over everything).
- Practical Typography: track caps only, 5–12 %+ for display.
- `screen-art-direction` rubric and team feedback: one ornament family, murti never smaller than people, no clutter
  on the Swamishri side.

## 9. Rejected ideas
- **Full-figure Swamishri walking**: too busy for a quiet night pond. The diya moment carries the idea of light.
- **Lotus mandala behind Thakorji**: a second, competing pattern; it was a halo cliché.
- **Moon in the sky**: that is Sharad Purnima's symbol, and this is an ordinary Sunday sabha. Keep moonlight for that
  utsav.
- **Lotuses at equal height across the width**: wallpaper, no direction. The V-shaped height profile was added to
  point to the darshan.

## 10. Critique (rubric, final render)
| Dimension | Score | Note |
|---|---|---|
| Devotion & focus | 5 | Thakorji is the largest, brightest window on the axis; Swamishri (diya) at 80 %; the thumbnail reads Thakorji first |
| Concept | 5 | One idea, the lotus-pond pichwai, carried across all three screens |
| Hierarchy & restraint | 4 | Three levels; the sky is kept empty. The pond could thin out a little more under the title |
| Composition & grid | 4 | Windows share one baseline; the sides mirror exactly. The left wing is title-heavy against Swamishri's window (intended asymmetry) |
| Light & depth | 4 | Sky → water → far/near lotuses → windows with shadow; one warm glow per darshan |
| Material & colour | 5 | Gold reads as leaf (gradient + falloff); only the darshan carries saturated colour; no pure white or black |
| Typography | 4 | Gujarati primary at 168 px, tracked caps; date at the 30 px minimum |
| Seamless craft | 4 | Crop and mask only; Thakorji's web photo is upscaled on drafts (final uses full size) |
| Triptych coherence | 5 | One palette, ornament family, border and pond across all screens |

Iterations: (1) the pond profile was tall under the title and crowded it, so it was lowered to 12 %; (2) the date
had shrunk below the minimum, so it was enlarged; (3) the shrine-pair crop was re-balanced (focal/zoom); (4) the side
screens' Ghanshyam Maharaj crop cut the feet at the window edge, so it was loosened (zoom 1.22) — full murti, pagh to
pedestal, with headroom.
