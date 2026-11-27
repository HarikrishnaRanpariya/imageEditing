# Team Canva templates (inspected via Canva MCP, 24 Nov 2026)

| Design | Title | Pages | Sizes | Role |
|---|---|---|---|---|
| DAGrB_078ao | "BACK TO" | 64 | mostly 2560×768 (centre); pages 38, 47–50 are 1920×1080 (side) | Library of past centre backdrops + some side screens (Chaturmas Niyams, Vasant Panchmi, Akshar-Purushottam Siddhant, Graduation Sabha, Annakut, APC Alumni Convention, Divyabhav …) |
| DAG81qn3wzE | "વચનામૃત સારંગપુર 3" | 14 | 2567×768 | Scripture backdrops: Vachanamrut, Harililamrut, Bhaktachintamani, Swamini Vato |

## Style patterns learned (now reproduced by layouts)
- **Cutout subjects on a deep gradient**: Thakorji left + Swamishri right, background removed, dark centre for the
  speaker (page 22) → `center/cutout-duo` (+ `telecast`) and `side/cutout`.
- **Bhagwan Swaminarayan painting at one side, scripture title on the other** on a dark textured field
  (DAG81qn3wzE pp. 2–3) → `center/pravachan` with a library photo or `--image assets/portraits/…`.
- **Scripture text as the centre** (Swamini Vato with prakaran/vat reference) → `side/quote` content; centre
  variant via `--center center/pravachan --title-gu "<reference>"`.
- **Circular dark "speaker" window** in the middle of the centre (DAG81qn3wzE p.1) → telecast_shape `center`.
- **Photo strip around a festival name** (Vasant Panchmi p.2) → `center/festival-mosaic`.
- **Guru + murti flanking a theme line** (Akshar-Purushottam Siddhant p.3) → `center/darshan-trio` / `cutout-duo`.
- Side pages (1920×1080 in Canva; our side screens are 1900×1080 — scale 0.99 when importing).

## Workflow
Mode A (upload finished renders) remains default. To start from a team page: `copy-design` with `page_numbers`,
then edit text/images in an editing transaction; never edit the originals.
