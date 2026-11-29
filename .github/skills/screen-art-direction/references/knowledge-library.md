# Knowledge library — what to learn from, and how it applies to our screens

Compiled Nov 2026 from web, GitHub, Reddit and Canva Design School research. ✓ = page read during research;
others are canonical references to consult. All links are also in the research DB
(`scripts/bapsla research search <word>`).

## Foundations (courses & books)
| Source | Takeaway for BAPS screens |
|---|---|
| CalArts *Fundamentals of Graphic Design* (Coursera) ✓ https://www.coursera.org/learn/fundamentals-of-graphic-design | Hierarchy comes from scale, weight, direction, texture, space — try those levers before adding decoration |
| Canva Design School — 20 elements & principles ✓ https://www.canva.com/learn/design-elements-principles/ | Line, scale, colour, repetition, negative space, symmetry, transparency, texture, balance, hierarchy, contrast, **framing**, grid, direction, movement, **depth**, typography, composition — use leading lines (rays, pillars) toward the hero; framing = our jharokha/arch |
| NN/g & IxDF on visual hierarchy ✓ https://www.nngroup.com/articles/visual-hierarchy-ux-definition/ | Value/saturation contrast (not hue) drives hierarchy → the hero is the brightest, most saturated thing |
| Practical Typography (Butterick) ✓ https://practicaltypography.com/letterspacing.html | Track caps 5–12 %, never lowercase; kerning always on |
| Ellen Lupton, *Thinking with Type* · Lupton & Phillips, *Graphic Design: The New Basics* | Two families max; layers and texture build depth |
| Josef Müller-Brockmann, *Grid Systems* · Timothy Samara, *Making and Breaking the Grid* | One module grid across centre + sides; break it once on purpose (the hero/arch) |
| Josef Albers, *Interaction of Color* | Colour is relative — judge gold on the final ground and on the LED wall |
| Robert Bringhurst, *The Elements of Typographic Style* | Pick a scale before sizing; never stretch type |
| Robin Williams, *The Non-Designer's Design Book* (CRAP) | Repetition of frame/motif/type across the triptych = coherence |
| Lidwell et al., *Universal Principles of Design* | Figure–ground, golden ratio/thirds, 80/20 |
| Owen Jones, *The Grammar of Ornament* (1856), Indian chapter | Ornament built from geometry and repetition — source for border and arch motifs |
| Austin Kleon, *Steal Like an Artist* | Build a reference board per festival; remix many sources, copy none |

## Sacred-art vocabulary (our "vernacular")
- **Pichwai** ✓ https://en.wikipedia.org/wiki/Pichwai — painted cloths hung *behind the deity*, changed by season and
  festival, gold/silver leaf on indigo. Our centre screen is a modern pichwai: pattern ground, framed centre,
  festival motifs, made to flatter the murti.
- **Jharokha** ✓ https://en.wikipedia.org/wiki/Jharokha — cusped balcony window; our Swamishri frame
  (`ornaments.jharokha`).
- Rajput/Mughal miniature borders — ruled gold line + patterned band; flat saturated field.
- Gold leaf as material — gradient, specular glints, fine keyline, grain.
- Silhouette/painterly: clean mask, one light direction, unifying paper/grain texture, no halos.

## Trends worth using (and ones to skip)
Canva *Design Trends 2026 — "Imperfect by Design"* ✓ https://www.canva.com/newsroom/news/design-trends-2026/ —
use **Texture Check** (tactile, surface-first materials) and **Explorecore** (calm layouts, clean serifs, space to
breathe). Skip Reality Warp, Notes-App Chic, Prompt Playground — not compatible with devotional dignity.

## Compositing craft
See `../../event-screen-design/references/pro-craft-checklist.md` (Reinhard colour transfer, light wrap, guided
filter / pymatting, grain match, LED levels).

## AI skills, MCPs and libraries (evaluated)
| Item | Licence | Verdict |
|---|---|---|
| anthropics/skills — `canvas-design`, `frontend-design`, `theme-factory` https://github.com/anthropics/skills | Apache-2.0 | Ideas adapted into this skill (concept → token plan → critique → refine) |
| Impeccable https://github.com/pbakaus/impeccable | Apache-2.0 | Critique vocabulary (bolder/quieter/distill/polish); rubric idea |
| Taste Skill https://github.com/Leonxlnx/taste-skill | MIT | Idea: gate designs in a real browser — we do this via render + QA |
| Canva connector https://mcp.canva.com/mcp | service | Use via `canva-screen-publish`; if MCP sign-in fails, sign in at canva.com in the browser and upload the PNGs |
| Figma MCP https://github.com/figma/mcp-server-guide | – | Only if the team adopts Figma |
| Photoshop MCP https://github.com/alisaitteke/photoshop-mcp · Photopea MCP https://github.com/attalla1/photopea-mcp-server | MIT | Skip in unattended agents (script execution); our layered PSD export opens in Photoshop/Photopea |
| ComfyUI / image-generation MCPs | – | **Never** for Bhagwan or the Gurus (devotional rule) |
| OpenAI GPT Image (`bapsla env generate`) | API | Environment-only assets (sky, clouds, water, textures, pattern grounds, ornament studies) with blocklist + face check + human approval |
| ImageMagick MCPs | – | Skip (published command-injection advisory) |
| blend_modes https://github.com/flrs/blend_modes | MIT | Candidate for Photoshop blend modes in finishing |
| pymatting https://github.com/pymatting/pymatting | MIT | Candidate for cutout edge refinement |
| pillow-lut-tools · colour-science | MIT · BSD-3 | `.cube` LUT grading / OKLab palette maths |
| fonttools · uharfbuzz · notofonts/gujarati | MIT · Apache-2.0 · OFL | Gujarati glyph coverage and shaping checks |

## Reddit communities (read-only, no login needed)
r/graphic_design (critique threads: "feedback on hierarchy, contrast, visual flow"), r/Design, r/typography,
r/photoshop, r/vfx and r/compositing (composite realism), r/VIDEOENGINEERING and r/LightingDesign (LED walls),
r/IndianArt. Use `redditKeyless` search; the archive is rate-limited — retry after a few seconds.
