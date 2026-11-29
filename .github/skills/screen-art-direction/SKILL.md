---
name: screen-art-direction
description: Art-director thinking for BAPS screens — write a devotional design concept and token plan before rendering, critique drafts with a scored rubric, avoid "template/AI" tells, and refine rather than add. Use when a design must look professional/artist-level rather than beginner, when the user says a sample is "too simple", "messy", "not premium", or asks for creative/innovative concepts, Photoshop- or Canva-level quality.
---

# Screen art direction

The difference between a beginner screen and an art-director screen is rarely more ornament — it is **one clear idea,
executed with restraint, checked honestly**. This skill wraps the render loop of `event-screen-design` with that
discipline. Devotional rules in `.github/copilot-instructions.md` always win over any creative instinct here.

## 1. Concept before pixels — `designs/<id>/concept.md`
Every design has a written concept, created *before* the spec is built or changed. `scripts/bapsla design new …`
(or `scripts/bapsla design concept <id>`) scaffolds it with the palette's hex values and motif/idea suggestions;
QA warns until every TODO is replaced. Like a painter who can explain each stroke, write:
- **Intent** — what a devotee should feel in the first two seconds, and why this event calls for it.
- **Name** the look in 2–3 words, rooted in the subject's own vernacular — temple, pichwai, jharokha, diya-light,
  gold leaf on indigo, dusk silhouette of the mandir — never a generic "modern/elegant".
- **Thought behind every colour** — each palette role, what it means (`scripts/bapsla motifs --colours`) and what it
  does for the darshan.
- **Objects and motifs** — chosen from `scripts/bapsla motifs <themes…>` (symbolism, usage rules, and how each is
  generated: SVG, `bapsla.ornaments` function, or CSS/SVG technique). One ornament family per set. If a needed
  object doesn't exist, add a generator to `bapsla/ornaments.py` and an entry to `config/motifs.json` — never
  AI-generate Bhagwan or the Gurus.
- **The one memorable thing.** Spend boldness in exactly one place (a monumental arch, one light ray, one huge
  Gujarati word); everything around it is quiet.
- **Depth and light plan**: background (atmosphere) → midground (architecture/ornament) → foreground (darshan,
  title); one source, one direction, the brightest value on Thakorji / Swamishri.
- **References consulted** — look before you design: Google Images, Pinterest, Behance/Dribbble, Canva templates
  and Design School, baps.org utsav galleries, the books in `references/knowledge-library.md`. Note what was taken
  from each (an idea, never a copied artwork).
- **Rejected ideas** — and why; this is the team's memory.
See `designs/sample-suvarna/concept.md` for a complete example.

## 1b. Modern, faithfully
"Modern" is a design language — Swiss grid, generous space, contemporary type, light, material — applied **around**
unchanged truths. Real mandirs only (`scripts/bapsla mandir list`: official photos from the BAPS Global Network, or
`mandir silhouette <id>` traced from them), murtis and gurus as authentic photos only, sampradaya facts and
scripture exact. Full rule: `.github/instructions/satsang-content.instructions.md` → "Modern changes the design,
never the faith". Every concept ends with a filled **Faithfulness check** (sources of every mandir, murti, guru
photo and text).

## 2. Token plan (write it, then review it)
4–6 named colours with hex (deep ground, gold dark/mid/light, ivory text, one festival accent) · type roles
(Gujarati display, English companion, label) with a scale (e.g. 1 : 1.618) · grid (centre: symmetric wings around
the hero; sides: thirds) · safe margins from `config/screens.json`. Re-read the plan against the brief: replace any
choice that would fit *any* event (generic template) with one that only fits *this* sabha/utsav.

## 3. Render → look → score (every draft)
Render `--draft`, view every PNG at full size **and** at thumbnail size (distance test), then score with
`references/critique-rubric.md`. Fix the lowest-scoring dimension first; re-render. Ship only when every dimension
≥ 4/5 and none of the tells below are present.

## 4. Tells that make a screen look templated / beginner
- Several things competing for attention (photo + ornament ring + brush stroke + badge…). One hero.
- Ornaments that don't belong to one family, or decoration added to fill space. Negative space is premium.
- Flat gold fills (gold is a *material*: dark→mid→highlight gradient, a fine keyline, a little grain).
- Photo rectangles, visible feather bands, halos, black voids, a subject floating with no contact shadow.
- Busy photo backgrounds (shrine walls, chandeliers, crowds) brighter than the subject.
- Pure white text/large white areas on LED; pure 0 black voids; hairlines < 3 px; banded gradients.
- Generic chrome: tracked eyebrow labels on everything, "01/02/03" numbering, bullet-dot meta strings, emoji,
  decorative arrows, taglines that say nothing.
- Fake bold/italic or stretched Gujarati; Gujarati and English at mismatched visual weight.
- Mismatched scale between sibling photos (murtis in a set must share crown-to-feet height).

## 5. Finish: refine, don't add
When the instinct is to add a new element, stop and ask what would make the existing ones more resolved: better
crop, better light, tighter spacing, more consistent ornament weight, richer material, quieter background. Then do
the craft pass in `event-screen-design/references/pro-craft-checklist.md` (seams, grain, black floor, scale).

## References
- `references/critique-rubric.md` — scored rubric used by the art director and the QA reviewer.
- `references/knowledge-library.md` — books, courses, Canva Design School, sacred-art vocabulary, current trends,
  tools/libraries/MCPs with licences — what each teaches and how it applies to our screens.

Credits: the concept-first / token-plan / "refine, don't add" workflow is adapted (not copied) from Anthropic's
Apache-2.0 `canvas-design` and `frontend-design` skills (github.com/anthropics/skills) and the critique vocabulary of
Impeccable (github.com/pbakaus/impeccable, Apache-2.0).
