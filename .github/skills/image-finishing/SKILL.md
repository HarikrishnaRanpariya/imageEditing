---
name: image-finishing
description: Pro finishing for BAPS screens using Photoshop / Lightroom / Canva / Figma techniques — masked adjustment-layer looks (grade, bloom, light leak, bokeh, vignette, grain, sharpen), background-removed cutouts with a safety gate, smart upscaling, layered PSD export, LED/projector/livestream output profiles, motion loops and AV hand-off packages. Use when asked to make screens "more premium/creative", change the mood, prepare files for the AV team, open in Photoshop/Photopea, or fix soft/blurry photos.
---

# Image finishing

| Creative-tool technique | BapslaScreen equivalent | Command |
|---|---|---|
| Adjustment layers + layer masks (Photoshop) | **Looks** = ordered stacks in `config/looks.json`, blended through a feathered mask that protects every darshan photo, murti window and org artwork (regions measured from the live DOM) | `--look <id>` on any `make`; `bapsla look apply <design> <look>`; `bapsla look list` |
| Levels / Curves / Lift-Gamma-Gain, Split toning (Lightroom) | `grade` op (lift/gamma/gain per channel, saturation, split_tone) | edit `config/looks.json` |
| Glow / Orton effect, Screen blend | `bloom` op | — |
| Light leaks / lens flares | `light_leak` op (Screen radial light) | — |
| Bokeh overlays | `bokeh` op | — |
| Vignette (Lens correction) | `vignette` op | — |
| Film grain (Lightroom Effects) | `grain` op (midtone-weighted, prevents banding on LED) | — |
| Unsharp Mask / Smart Sharpen | `sharpen` op (always on in looks; safe everywhere — no colour change) | — |
| Remove Background / Select Subject (Photoshop, Canva BG Remover) | **Cutouts** (`bapsla/cutout.py`, ISNet via rembg, offline) with hole-fill, edge feather, base fade and a **quality gate** (subject found, ≤25 fragments, no thin attachments like chair rails, faces fully inside, not clipped by the photo edge). Rejected → **photo dissolve** (`plates.blend_plate`: subject sharp, surroundings fade, face kept in the solid zone) | layouts `center/cutout-duo`, `side/cutout` |
| Image Size → Preserve Details / Bicubic Smoother | Lanczos resample to exact display size + light unsharp (no AI likeness change) — automatic when a photo must be enlarged | automatic |
| Layered PSD | `layered/*.psd`: Design (photos hidden) · each Photo layer at its position · Final — opens in Photoshop, **Photopea (free, browser)**, Affinity, GIMP | automatic on final render |
| Export for screens (Canva/Figma presets) | `profiles/projector/` (gamma + contrast) and `profiles/stream/` (16–235 broadcast-safe) next to the LED masters | automatic on final render |
| Motion (Canva Animate / After Effects loop) | `--animate`: seamless MP4 + GIF; only background layers move | `--animate` |
| Smart Objects / templates | layouts are HTML/CSS templates driven by `spec.json` — re-render instead of editing pixels | `bapsla design render <id>` |
| Package / Collect for output (InDesign) | zip with manifest for the AV team | `bapsla deliver <design>` |

## Output quality pipeline (what guarantees "top-notch" pixels)
- **Colour:** one working space, sRGB. Source photos with embedded ICC profiles are converted (never graded) in
  `bapsla/colour.py`; Chrome runs with `--force-color-profile=srgb`; every PNG master, raw, preview and profile is
  tagged with the sRGB ICC profile.
- **No lossy intermediates:** resampled photos and window plates are lossless PNG; render-ready photo copies are
  JPEG q95 with 4:4:4 chroma. Derivatives are keyed by source identity + size + recipe version.
- **Chrome never resamples a photo:** `resample_for_box` prepares every photo at its exact displayed size
  (Lanczos down *and* up; light unsharp only when enlarging).
- **Protected pixels are exact:** the look mask is 0.0 over every protected box (feather lies outside it),
  sharpening goes through the same mask, unreadable cutout alpha fails closed. QA check `protected` **fails** if a
  single darshan/artwork pixel differs from `*.raw.png`. In-template grain sits under the photos.
- **Banding:** ±1 LSB triangular dither on the finished environment at 8-bit quantisation.
- **Provenance:** each slot records `provenance` (`full` / `single-size` / `web-fallback` / `draft-web`); QA warns
  when a final render fell back to the ~600 px web copy.
- **Supersampling (opt-in):** `"supersample": 2` on a format in `config/screens.json` captures at 2× and
  box-downsamples. Measured on Kamal Talai: ~2.6 % of pixels change (smoother thin keylines), 4× capture time — use
  for final masters with fine ornament, not for drafts.
- **Motion:** only background layers move (dust, halo, sweep) at 24 fps; photos never zoom; the sweep is masked off
  photos and artwork, dust off photos; QA fails `motion-protected` if any darshan pixel changes between frames.
- **Window plates:** after all environment effects the murti's own pixels (tight silhouette, crown to feet) are
  restored exactly from the photo.
- **AI environment assets (optional):** `scripts/bapsla env generate <id> --kind sky|clouds|water|texture|
  pattern-ground|ornament-study|light --prompt "…"` (OpenAI GPT Image, needs `OPENAI_API_KEY`). Prompt blocklist,
  "no figures/faces/text" wrapper, text-to-image only, YuNet face check, unapproved until
  `scripts/bapsla env approve <id>`. Use from templates as `{{assets}}/environment/<id>.png`. Never for Bhagwan,
  the Gurus, murtis, people, text or logos.

## Devotional guardrails for every technique
- Looks never touch protected regions (darshan photos, murtis, gurus, official art). Don't add a look op that
  bypasses the mask, and never "beautify", relight, recolour, face-retouch or AI-upscale a likeness.
- Cutouts change only transparency, never pixels. A rejected cutout is never forced; it becomes a photo dissolve.
- Consistent scale across a pack: slots with `face_h`/`face_y` place every guru photo by head size and eye-line.
- No mirroring of photos (mirrored layouts are fine), no stretching, no generative fill around Bhagwan or the Gurus.

## Choosing a look
devotional sabha → `temple-glow` · katha/pravachan → `soft-matte` · utsav → `festive-sparkle` · night/Sharad
Purnima/Janmashtami/murti on stars → `moonlight` · youth/modern → `cinematic` · professional/brand → `brand-clean`.
Compare `*.raw.png` (unfinished) with the finished PNG before approving.
