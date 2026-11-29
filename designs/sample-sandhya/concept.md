# Concept — Satsang Sabha ("Sandhya")

Design `sample-sandhya` · 2026-11-29 · category `sabha` · palette `sandhya-dusk` · centre `center/sandhya`
(`options.mandir = los-angeles`), sides `side/sandhya`.

## 1. Intent
The calm of evening arti. In two seconds a devotee should see Thakorji glowing in a gold window, then *our own
mandir* standing against the setting sun, then Swamishri in prayer. The feeling: the day is ending, and we turn
home to Bhagwan.

## 2. Name of the look
**Sandhya** (સંધ્યા), a painted dusk.

## 3. Thought behind every colour
Palette `sandhya-dusk`. The violet upper sky is the night arriving; it shades into an amber horizon, the last light
and the colour of the arti flame. Gold appears only on the window frame and the title. The mandir silhouette is
near-black violet, so it reads as the sun setting behind it rather than as a hole. Saturated colour belongs to the
darshan photos.

## 4. Objects and motifs (and why)
- **Real mandir silhouette, front elevation** (`options.mandir_view = "front"`, from the team-provided frontal photo): BAPS Shri Swaminarayan Mandir, Los Angeles (`scripts/bapsla mandir silhouette --view front
  los-angeles`). Its massing is traced from the official BAPS Global Network photo, so the shikhars, domes and wings
  sit in their true positions and heights. Its finials are drawn: an amalaka, a kalash, and a dhaja on a slim pole
  at each measured apex. Those replace the noisy flag pixels from the photo. The mandir is named under the
  shoreline.
- **Reflection in still water**: stillness and introspection.
- **Parikrama colonnade and chhatris**: a generic decorative ground line, not presented as any particular building.
- **Birds**: the soul returning home at dusk.
- **Gold arch window**: frames Thakorji as darshan.

## 5. Creative idea
`sandhya` + `light-from-within`. **The one memorable thing:** the sun setting directly behind the real mandir's
central shikhar, with rays fanning upward toward the title.

## 6. Composition, depth and light
Depth runs far hills → mandir on the horizon → colonnade → water. A single light source, the low sun, sits behind
the mandir. Thakorji's window is the larger darshan (500×640); Swamishri's dissolve is smaller (480×620), per QA
`murti-scale`. Eye path: Thakorji → sun and mandir → title → Swamishri.

## 7. Typography
Kicker "॥ શ્રી સ્વામિનારાયણો વિજયતે ॥" → "સત્સંગ સભા" in gold display → "Satsang Sabha" in Cinzel between rules →
date. The mandir's name is in small tracked caps at the waterline.

## 8. References consulted
- BAPS Global Network, the Los Angeles mandir page and its official photograph.
- Silhouette-painting and dusk-poster references: layered depth, a single sun.
- User feedback (Nov 2026): the raw photo trace was "correct but not elegant in kalash and dhaja". The finials are
  now drawn.

## 9. Rejected ideas
- **Generic shikharbaddha skyline as "the mandir"**: an invented building.
- **Fully re-drawn vector mandir from measurements**: tidy, but it lost the real wing domes and massing.
- **Raw photo trace**: faithful, but its flags and poles were pixel noise.
- **Swamishri's dissolve larger than Thakorji's window**: it broke the murti-scale rule.
- **Moon instead of sun**: the moon belongs to Sharad Purnima.

## 10. Faithfulness check
- Mandir shown: `los-angeles`, BAPS Shri Swaminarayan Mandir, Los Angeles (Chino Hills, CA), traced from
  https://www.baps.org/losangeles/home. Massing unaltered; finials drawn at the real apexes (a dhaja on every
  shikhar, verified against the photo).
- Murti and guru photos: Thakorji `md-43-20261120A` (LA daily darshan); Swamishri `881635` (vicharan). baps.org blocks its full-size original (HTTP 403), so the ~600 px web copy is used; it fills the 480×620 dissolve at about 1:1. A sharper alternative with a full-size original, 882853, was tried and rejected (bust only, busy background).. Authentic
  photos; the dissolve only softens the edges. The murti window is larger than the guru dissolve.
- Text: "સત્સંગ સભા / Satsang Sabha", the date and the kicker. No scripture.
