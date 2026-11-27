---
applyTo: "templates/**,assets/**,designs/**"
description: "Rules for authoring screen layouts, ornaments and design specs"
---
# Layout & design-spec rules

- A layout = one HTML file in `templates/<center|side>/` **plus** an entry in `templates/layouts.json` (kind, slots,
  slot queries, text keys). The renderer reads slot geometry from `data-slot` elements, so every photo slot must use
  `{{> partials/arch-photo.html …}}` or `{{> partials/rect-photo.html …}}` with literal or `@var` x/y/w/h.
- Canvas size comes from the screen format (`--W`/`--H`). Design for the exact pixel canvas: 2560×768 center,
  1900×1080 sides. Keep critical content inside `safe_margin_pct`.
- All colour comes from palette CSS variables (`--bg1..3`, `--accent`, `--accent2`, `--text`, `--muted`). Never
  hard-code hex colours in a layout except neutral blacks for shadows.
- Ornaments are SVG masks tinted with `background: var(--accent)`; regenerate with `scripts/bapsla ornaments`.
- Text elements that can vary in length must have `data-fit data-min="{{min_text}}"` (or a larger minimum for titles)
  and a fixed box (`width`, `max-height`). QA fails on overflow.
- Fonts: Cinzel (English display), Cormorant Garamond (English body/italic), Montserrat (meta), Noto Serif Gujarati /
  Mogra (Gujarati), Noto Serif Devanagari (Sanskrit). All bundled in `assets/fonts` (OFL).
- Photos: `object-fit: cover` with focal-point positioning by default; the renderer switches to `contain` + blurred
  backdrop when the crop would be too aggressive. Never flip (`scaleX(-1)`) a photo — `mirror` options swap layout
  sides only.
- Design specs (`designs/<id>/spec.json`) are the source of truth. Pin a photo with
  `"slots": {"hero": {"media_id": "881494"}}`; override crop with `"focal": [x, y]` (0–1) or `"fit": "contain"`.
- After changing a layout, render an existing design with `--draft`, open `designs/<id>/preview.png`, and fix QA
  issues before committing.
