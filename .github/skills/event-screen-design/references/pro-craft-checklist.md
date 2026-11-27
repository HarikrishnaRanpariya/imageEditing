# Pro craft checklist — "no one can tell it was edited"

Distilled from compositing practice (Photoshop/PHLEARN/Glyn Dewis-style compositing, Nuke LightWrap/Grain, Reinhard
colour transfer, guided-filter matting) and from user feedback on real renders. Every technique here works on the
**environment around** a darshan photo; the murti / Swamishri pixels themselves are never changed.

## Review a render like a viewer, then like an art director
1. **First glance (2 s, from the back of the hall):** where does the eye land? It must be Thakorji / Swamishri.
   Anything brighter or busier than the murti — shrine pillars, chandeliers, walls, a ring/brush ornament — is a defect.
2. **Seams:** look for rectangles, hard photo edges, a pale slab under the feet, halos, a black void inside a window.
3. **Scale:** murtis in sibling windows share one crown-to-feet height (wide groups may be width-limited); crowns never
   touch or get cut by the arch; head-room is consistent.
4. **Light:** one light direction for the whole set; environment shadows agree with it.
5. **Texture:** the synthetic parts (clouds, receded shrine, gradients) carry the same grain as the photo.

## Techniques (and where they live)
| Tell | Fix | Implementation |
|---|---|---|
| Busy shrine architecture competing with the murti | **Spot-lit sanctum**: background falls into shadow with distance from the murti group's hull; jali behind the group dimmed to the hull-edge level; the figures (closed mask) keep every pixel | `plates.window_plate` (`fall`, `inner`) |
| Matting slivers (pillar edge, chandelier chain) stretching the hull / shrinking scale | Crown line comes from the **bodies** (opened mask, small islands dropped); mask above it is ignored | `plates._body`, `measure`, `_soft_subject` |
| Rectangle edge / black void inside a window | Environment extension: cover-fit, heavily blurred copy of the receded background + smoothstep feather | `window_plate` |
| Murtis "floating" | Floor shadow below the feet line; ambient occlusion from the arch art's alpha | `window_plate` |
| Pale translucent slab below the murtis | Remove the artwork's mist sheet inside windows (alpha only) | `plates.floor_cut` |
| Flat cloud line | Foreground billowed cloud veil in one median cloud colour, clamped below the feet | `plates.cloud_veil` |
| Environment smoother than the photo; LED banding | Grain matched to the photo's own noise (MAD estimate), midtone-weighted, environment only | `window_plate` finish |
| Crushed blacks on LED | Environment floor ≈ 7/255; never pure 0 in a lit area | `window_plate` finish |
| Ornament clutter around Swamishri | One frame (jharokha) mirroring the Thakorji frame; no extra rings/brush strokes | `templates/center/suvarna.html` |

Candidates not yet implemented (all likeness-safe, environment-only): background-only Reinhard LAB colour match
(strength 0.2–0.4) toward the murti palette; light wrap of the backdrop into the outer rim of **cutouts** (not plates);
guided-filter / `pymatting` edge refinement for cutouts (MIT, needs an optional dependency).

## LED / stage numbers (rules of thumb)
Darkest lit background 7–14/255 · whites capped ~235–245 on large areas · strokes ≥ 3 px at native resolution ·
key content 5–8 % inside the edges · add 1–2 % grain or dither to wide gradients · lower saturation on big gold fields.

## Sources
- Reinhard et al., *Color Transfer between Images* (2001) — https://www.cs.tau.ac.il/~turkel/imagepapers/ColorTransfer.pdf
- Foundry Nuke LightWrap / Grain reference — https://learn.foundry.com/nuke/
- He et al., Guided Image Filtering — http://kaiminghe.com/eccv10/
- pymatting (MIT) — https://github.com/pymatting/pymatting
- Adobe Photoshop: Select and Mask / Levels — https://helpx.adobe.com/photoshop/using/refining-selection-edges.html
- PHLEARN compositing tutorials — https://phlearn.com/tutorial/ · Glyn Dewis — https://www.glyndewis.com/
