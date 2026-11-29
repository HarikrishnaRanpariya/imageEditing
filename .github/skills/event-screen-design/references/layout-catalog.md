# Layout catalog

Registry: `templates/layouts.json` · HTML: `templates/<kind>/<name>.html` · Partials: `templates/partials/`.

| Layout | Screen | Slots (auto query) | Use for |
|---|---|---|---|
| `center/modern-editorial` | center | `hero` Swamishri | Asymmetric, spacious title with a portrait and restrained accents. |
| `center/modern-architectural` | center | `left` Thakorji · `right` Swamishri | Paired portraits with a subtle temple silhouette and architectural lines. |
| `side/modern-editorial` | side | `photo` Thakorji | Minimal companion with bilingual title and a contained photograph. |
| `center/darshan-trio` | center 2560×768 | `left` Thakorji (bhagwan-swaminarayan, no gurus) · `right` Swamishri (mahant-swami, no murti) | Default sabha backdrop; any utsav. Title Gujarati + English centred, divider, subtitle, date. |
| `center/hero-panorama` | center | `hero` Swamishri landscape | Special sabhas, vicharan welcome, when a striking wide photo exists. `options.mirror: true` puts the photo on the left. |
| `center/parampara` | center | `p1…p7` Guru Parampara (uses `assets/portraits/<id>.jpg` first) | Guru Purnima, Pramukh Varni, Akshar-Purushottam themes, foundation days. |
| `side/darshan` | side 1900×1080 | `hero` Swamishri landscape | Daily darshan with caption + date/location. Auto-switches to `side/darshan-portrait` for portrait/square photos. |
| `side/darshan-portrait` | side | `hero` | Portrait darshan in an arch, blurred backdrop, caption column. |
| `side/quote` | side | `photo` Swamishri | Swamini Vat / Vachanamrut quote (GU + EN + reference). `quote` block in spec. |
| `side/welcome` | side | `photo` Thakorji | Welcome, announcements, programme schedule (`text.schedule` list of `{time,item}`). |
| `center/kirtan` | center | `left` Thakorji · `right` Swamishri | Classic kirtan: arches + dark lower band (telecast). |
| `center/kirtan-stage` | center | `left` Thakorji cutout · `right` Swamishri dissolve | **Default kirtan & sabha** centre (stage system): subjects dissolve into a designed dark floor; `options.waves` toggles sound-lines. |
| `center/pravachan-stage` | center | `topic` Swamishri bust | **Default pravachan** centre: image bay · dark speaker bay · title bay; head-size placement (`face_h`/`face_y`). |
| `center/pravachan` | center | `topic` | Topic photo + topic title; mid-centre bottom dark (telecast_shape center). |
| `center/festival` | center | `left` · `right` arches | Classic utsav backdrop with optional motifs. |
| `center/festival-mosaic` | center | `t1…t6` past celebration photos | Diwali, Vasant Panchami, Yogi/Pramukh Jayanti, Fuldol. |
| `center/festival-medallion` | center | `medal` Thakorji · `bg` celebration photo | Hari Jayanti, Janmashtami, Sharad Purnima, Annakut. |
| `center/art-windows` | center | `left/center/right` murti darshan | Artwork with transparent windows (Sinhasan_Stars). |
| `center/murti-singhasan` | center | 3 murti bays | Generated carved singhasans (alternate). |
| `center/background-art` | center | `art` | Org artwork full-bleed, text only in safe zones. |
| `center/pro-brand` / `center/pro-split` | center | — / `photo` | Professional brand backdrop (logo, title), optional photo panel. |
| `side/art-window` | side | `hero` murti | One arch of the artwork on stars + clouds. |
| `side/festival-message` / `side/topic` | side | `photo` | Utsav card / pravachan topic card. |
| `side/topic-stage` | side | `photo` Thakorji cutout | Side companion of the stage system (kirtan, pravachan, sabha). |
| `side/lyrics` | side | — | Kirtan lyrics; per-stanza live slides. |
| `side/background-focus` / `side/background-panorama` | side | `art` | Artwork cropped to figures / full panorama band. |
| `side/pro-title` / `side/slide-background` | side | optional `photo` / — | Brand card / empty slide backgrounds for decks. |
| `side/murti` | side | `hero` murti | Murti in a generated singhasan. |
| `center/modern-architectural` | center | `thakorji` + `mandir` + `guru` | "Mandir in the Light": Swiss-grid triptych — Thakorji (widest) · the REAL mandir's official photo (`mandir` slot, named on screen) · Swamishri (narrower). |
| `center/sandhya` options | center | — | `options.mandir: "<id>"` draws the REAL mandir's silhouette (traced massing + drawn kalash/dhaja, named at the waterline); `options.mandir_view: "front"` uses a registered front elevation. |
| `center/kamal-talai` / `side/kamal-talai` | center / side | `thakorji` + `guru` / `photo` | Lotus-pond pichwai on indigo: gold line lotus pond (`ornaments.kamal_talai`, V-shaped height profile pointing to the darshan), ruled gold border, gilt jharokha windows (Swamishri at 80 % of Thakorji). Example + full concept: `designs/sample-kamal-talai/`. |

Any side layout can be shown mirrored with `options.mirror: true`; categories set the right screen to
`{"same_as": "left"}` which renders the left content mirrored.

## Spec fragments
```jsonc
"screens": {
  "left":   { "layout": "side/darshan", "slots": { "hero": { "media_id": "881494", "focal": [0.52, 0.30] } },
              "text": { "caption": "Swamishri performs his daily puja", "meta": "08 Nov 2026 · Gondal" } },
  "center": { "layout": "center/hero-panorama", "options": { "mirror": true },
              "slots": { "hero": { "query": { "subject": "mahant-swami", "scene": "blessing" } } } },
  "right":  { "layout": "side/quote", "quote": { "source": "vato", "prakaran": 3, "number": 12 } }
}
```
Slot keys: `media_id` (library), `file` (path, e.g. `assets/portraits/yogiji-maharaj.jpg`), `query` (merged into the
layout's default query), `focal` [x,y], `fit` (`cover`|`contain`), `label` (name plate inside arch), `cutout` (`true` = gated hard cut,
`"blend"` = photo dissolve). Layout slots may also set `face_h` / `face_y` (head size / eye-line as fractions of the box).
Screen keys: `layout`, `slots`, `text`, `options`, `quote`, `lock_layout` (disable automatic portrait variant).

## Adding a layout
1. Copy the closest HTML file; keep `{{> partials/base.css}}` and `{{> partials/runtime.html}}`.
2. Place photo slots with `{{> partials/arch-photo.html slot=<name> x=… y=… w=… h=…}}` or `rect-photo.html`.
3. Text boxes: fixed width + max-height + `data-fit data-min="{{min_text}}"`.
4. Register it in `templates/layouts.json` with `kind`, `slots` (`role`, `query`, optional `fallback`), `text`.
5. Render an existing design with the new layout using `--draft`, inspect, then add a row to this table.
