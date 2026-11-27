# Critique rubric (score 1–5 each; ship at ≥ 4 everywhere)

Look at every screen full size, then as a ~400 px thumbnail (≈ the view from the back row), then the triptych
side by side (`preview.png`).

| # | Dimension | 5 = art-director | 1–2 = beginner | Typical fix |
|---|---|---|---|---|
| 1 | **Devotion & focus** | Eye lands on Thakorji/Swamishri first, in the thumbnail too; murti never smaller than people photos | Ornament, title or background wins the first glance | Dim/blur environment, enlarge the hero, remove the competitor |
| 2 | **Concept** | One nameable idea from temple/sacred-art vernacular, carried across all screens | A collection of nice parts; could be any event | Rewrite the concept; delete parts that don't serve it |
| 3 | **Hierarchy & restraint** | 3 levels max (hero → title → detail); bold in one place; ≥ 30 % calm space | Everything the same weight; filled corners | Remove before shrinking; one accent colour |
| 4 | **Composition & grid** | Symmetric wings or thirds; shared baselines; optical (not box) centring; safe margins | Elements float; uneven gutters; text near edges | Snap to the grid; mirror sides exactly |
| 5 | **Light & depth** | One light direction; background → architecture → hero layers with atmosphere between | Flat; mixed light; subject floating | Radial glow behind hero, contact/occlusion shadow, haze between layers |
| 6 | **Material & colour** | Gold reads as metal leaf; deep, rich ground; ivory not white; LED-safe levels | Flat yellow gold; muddy or neon; pure white glare | Gradient + keyline + grain; cap whites 235–245; floor ~8/255 |
| 7 | **Typography** | Gujarati primary, English companion at matched weight; caps tracked 5–12 %; real kerning; ≥ min_text_px | Default fonts; fake bold; crowded matras; tiny text | Type scale, tracking, leading for conjuncts |
| 8 | **Seamless craft** | No one can tell where a photo was composited: no seams, halos, voids, banding; grain matches | Rectangles, feather bands, pale slabs, halos | `event-screen-design/references/pro-craft-checklist.md` |
| 9 | **Triptych coherence** | Centre carries title + darshan; sides mirror each other in weight and brightness; one palette & ornament family | Three unrelated images | Shared tokens; mirrored layouts |

Record the scores with the verdict: `scripts/bapsla history log feedback review --data
'{"design_id":"…","scores":{"focus":4,"concept":4,…},"verdict":"…","fixes":[…]}'`.
