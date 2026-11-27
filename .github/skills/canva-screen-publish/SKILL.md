---
name: canva-screen-publish
description: Publish rendered BAPS screen sets to Canva, or build/edit them inside Canva using the Canva MCP server (https://mcp.canva.com/mcp) and the team's reference templates. Use when the user asks to upload to Canva, use/update the Canva center or side templates, export from Canva, or let volunteers tweak a design in Canva.
---

# Canva Screen Publish

## Setup (one time)
- MCP server is configured as **`canva`** (HTTP, OAuth) in `.vscode/mcp.json` (VS Code) and
  `~/.copilot/mcp-config.json` (Copilot CLI). On first use, Canva opens a browser login — the user signs in and
  approves access. If tools named `canva-*` / `mcp_canva_*` are not available, ask the user to start the server
  (VS Code: *MCP: List Servers → canva → Start*) and complete login.
- **If MCP sign-in fails ("unable to sign in" popup or tools are interrupted):** open https://www.canva.com in the
  VS Code integrated browser (`openBrowserPage`) and let the user log in there themselves; never type their
  credentials. Then upload the rendered PNGs manually (Create a design → Custom size W×H → Uploads → drag PNG) or use
  the browser tools on their signed-in tab. Retry the MCP later: *MCP: List Servers → canva → Restart*, sign out and
  back in at canva.com first, allow pop-ups, and approve the "Canva AI Connector" consent screen in the same browser
  profile as the Canva session. Canva Design School (https://www.canva.com/learn/) needs no login.
- Reference designs (from `config/sources.json → canva.reference_designs`):
  - `DAGrB_078ao` — https://www.canva.com/design/DAGrB_078ao/edit
  - `DAG81qn3wzE` — https://www.canva.com/design/DAG81qn3wzE/edit
  (Share-key edit links are kept out of git because the repo is public — open these signed in to the team's Canva.)
  On first connection, inspect both (get design / get design content / pages), record which one is the center
  (2560×768) and which is the side (1900×1080) template, and update the `role` fields in `config/sources.json`.
  Also note their fonts, colours and element structure in
  `.github/skills/canva-screen-publish/references/templates.md` (create it) so future runs reuse them.

## Two publishing modes
**A. Upload finished renders (default, pixel-exact)**
1. `scripts/bapsla design render <id>` → QA pass.
2. Upload each PNG (`designs/<id>/<id>_<pos>_<WxH>.png`) as a Canva asset (upload-asset tool). Use an asset name
   `<id> <position>`.
3. Create a design per screen with custom dimensions equal to the format (2560×768 / 1900×1080) containing the
   asset full-bleed — or, if the user prefers, add pages to an existing event design.
4. Return the Canva edit links.

**B. Edit the Canva templates (when volunteers want to keep editing in Canva)**
1. Copy/duplicate the reference template (never edit the original template in place).
2. Use the editing-transaction tools: start transaction → replace image elements with library photos
   (upload the render-ready photo from `library/render/…` produced by `scripts/bapsla library fetch <media_id>`) →
   replace text elements (title, Gujarati title, date, quote + reference) → commit.
3. Export PNG at the exact pixel size and compare against the QA rules (size, devotional focus, readable text).

## Always
- Log every publish: `scripts/bapsla history log canva publish --data '{"design_id":"…","canva_design_id":"…","url":"…","mode":"upload|template"}'`.
- Respect the devotional rules (authentic photos only; no Canva AI image generation of Bhagwan or the Gurus;
  no "Magic" face edits; no flipping).
- Canva tool names vary by server version — list available tools first and pick the matching ones
  (search designs, get design, upload asset, create design, start/perform/commit editing transaction, export).
