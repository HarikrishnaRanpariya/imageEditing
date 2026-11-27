// Extension: bapsla-screen
// First-class Copilot tools for the BapslaScreen toolchain (BAPS event backdrop & side-screen design),
// plus hooks: session context injection, history-file protection, and automatic Canva activity logging.
// Every tool shells out to `scripts/bapsla --json …` so the CLI stays the single source of truth.

import { joinSession } from "@github/copilot-sdk/extension";
import { spawn } from "node:child_process";
import { appendFileSync, mkdirSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = resolve(dirname(fileURLToPath(import.meta.url)), "..", "..", "..");
const CLI = join(ROOT, "scripts", "bapsla");

function run(args, timeoutMs = 10 * 60 * 1000) {
    return new Promise((resolvePromise) => {
        const child = spawn(CLI, ["--json", ...args], { cwd: ROOT, env: { ...process.env, BAPSLA_ACTOR: "copilot" } });
        let out = "";
        let err = "";
        const timer = setTimeout(() => child.kill("SIGTERM"), timeoutMs);
        child.stdout.on("data", (d) => (out += d));
        child.stderr.on("data", (d) => (err += d));
        child.on("close", (code) => {
            clearTimeout(timer);
            if (code === 0) {
                resolvePromise({ textResultForLlm: out.trim() || "(no output)", resultType: "success" });
            } else {
                resolvePromise({
                    textResultForLlm: `bapsla ${args.join(" ")} failed (exit ${code}).\n${out.trim()}\n${err.trim().slice(-2000)}`,
                    resultType: "failure",
                });
            }
        });
        child.on("error", (e) =>
            resolvePromise({ textResultForLlm: `Could not start ${CLI}: ${e.message}`, resultType: "failure" }));
    });
}

const opt = (flag, value) => (value === undefined || value === null || value === "" ? [] : [flag, String(value)]);
const many = (flag, values) => (Array.isArray(values) ? values.flatMap((v) => [flag, String(v)]) : []);

function appendHistory(stream, action, data) {
    const dir = join(ROOT, "history");
    mkdirSync(dir, { recursive: true });
    const entry = { ts: new Date().toISOString(), stream, action, actor: "copilot", source: "extension", ...data };
    appendFileSync(join(dir, `${stream}.jsonl`), JSON.stringify(entry) + "\n", "utf8");
}

const DESIGN_FIELDS = {
    title: { type: "string", description: "English event title, e.g. 'Ravi Sabha'" },
    title_gu: { type: "string", description: "Gujarati title, e.g. 'રવિ સભા'" },
    subtitle: { type: "string", description: "Theme / subtitle line (short)" },
    date: { type: "string", description: "Event date YYYY-MM-DD" },
    venue: { type: "string", description: "Venue id from config/venues.json (default main-sabha-hall)" },
    palette: { type: "string", description: "kesari-gold | royal-maroon | night-indigo | ivory-lotus | festive-emerald" },
    festival: { type: "string", description: "Festival id from config/themes/satsang.json (sets palette + photo query)" },
    left: { type: "string", description: "Layout for the left screen, e.g. side/darshan" },
    center: { type: "string", description: "Layout for the center screen, e.g. center/darshan-trio" },
    right: { type: "string", description: "Layout for the right screen, e.g. side/quote" },
    quote: { type: "string", description: "vato:<prakaran>.<number> or vachanamrut:<number>" },
    schedule: { type: "array", items: { type: "string" }, description: "Items like '7:00 PM|Dhun & Prarthana'" },
    id: { type: "string", description: "Optional design id (default <date>-<slug>)" },
};

function designArgs(a) {
    return [
        ...opt("--title", a.title), ...opt("--title-gu", a.title_gu), ...opt("--subtitle", a.subtitle),
        ...opt("--date", a.date), ...opt("--venue", a.venue), ...opt("--palette", a.palette),
        ...opt("--festival", a.festival), ...opt("--left", a.left), ...opt("--center", a.center),
        ...opt("--right", a.right), ...opt("--quote", a.quote), ...many("--schedule", a.schedule), ...opt("--id", a.id),
    ];
}

const session = await joinSession({
    tools: [
        {
            name: "bapsla_screens",
            description: "List screen formats (pixel sizes, safe margins, min text size) and venues (which screen positions use which format).",
            parameters: { type: "object", properties: {} },
            skipPermission: true,
            handler: () => run(["screens"]),
        },
        {
            name: "bapsla_library_sync",
            description: "Sync the local photo library from BAPS vicharan day pages (baps.org). Indexes captions/tags, downloads web-size images, analyses faces/quality. Slow (polite 1 page/s). Use days for recent, or since/until for backfills.",
            parameters: {
                type: "object",
                properties: {
                    days: { type: "integer", description: "Sync the last N days (default 7)" },
                    since: { type: "string", description: "YYYY-MM-DD start (overrides days)" },
                    until: { type: "string", description: "YYYY-MM-DD end (default today)" },
                    index_only: { type: "boolean", description: "Index captions only, don't download images" },
                },
            },
            handler: (a) => run(["library", "sync", ...opt("--days", a.days), ...opt("--since", a.since),
                ...opt("--until", a.until), ...(a.index_only ? ["--no-download"] : [])], 60 * 60 * 1000),
        },
        {
            name: "bapsla_library_search",
            description: "Ranked search of the vicharan photo library. subject: bhagwan-swaminarayan|mahant-swami|pramukh-swami|yogiji-maharaj|shastriji-maharaj|bhagatji-maharaj|gunatitanand-swami|murti|mandir. scene: puja|darshan|sabha|arti|kirtan|blessing|children|festival|scripture|travel. Returns media ids, captions, dates, local_web paths (view them!) and scores.",
            parameters: {
                type: "object",
                properties: {
                    subject: { type: "string" }, scene: { type: "string" }, text: { type: "string" },
                    orientation: { type: "string", enum: ["landscape", "portrait", "square", "panorama"] },
                    since: { type: "string" }, until: { type: "string" }, festival: { type: "string" },
                    exclude: { type: "array", items: { type: "string" }, description: "subjects to exclude" },
                    limit: { type: "integer" },
                },
            },
            skipPermission: true,
            handler: (a) => run(["library", "search", ...opt("--subject", a.subject), ...opt("--scene", a.scene),
                ...opt("--text", a.text), ...opt("--orientation", a.orientation), ...opt("--since", a.since),
                ...opt("--until", a.until), ...opt("--festival", a.festival), ...many("--exclude", a.exclude),
                ...opt("--limit", a.limit)]),
        },
        {
            name: "bapsla_library_item",
            description: "op=show: one library photo's metadata; op=fetch: download its full-size original and create a render-ready copy; op=stats: library statistics and tag counts.",
            parameters: {
                type: "object",
                properties: { media_id: { type: "string" }, op: { type: "string", enum: ["show", "fetch", "stats"] } },
                required: ["op"],
            },
            skipPermission: true,
            handler: (a) => run(a.op === "stats" ? ["library", "stats"] : ["library", a.op, String(a.media_id)]),
        },
        {
            name: "bapsla_scripture",
            description: "Authentic content from anirdesh.com. op=vato (prakaran+number), vachanamrut (number 1-273, full text), vachanamrut-quote (a complete paragraph that fits a screen), diksha (Satsang Diksha shlok 1-315: Sanskrit + GU + EN), kirtan (ref part.number: lyrics by stanza), pick-vato (short complete vat), search (cached text), sites (all anirdesh sections). Returns exact references.",
            parameters: {
                type: "object",
                properties: {
                    op: { type: "string", enum: ["vato", "vachanamrut", "vachanamrut-quote", "diksha", "kirtan", "pick-vato", "search", "sites"] },
                    ref: { type: "string", description: "kirtan part.number" }, lang: { type: "string", enum: ["en", "gu"] },
                    prakaran: { type: "integer" }, number: { type: "integer" }, seed: { type: "integer" },
                    max_en: { type: "integer" }, query: { type: "string" },
                },
                required: ["op"],
            },
            skipPermission: true,
            handler: (a) => {
                if (a.op === "vato") return run(["content", "vato", String(a.prakaran), String(a.number)]);
                if (a.op === "vachanamrut") return run(["content", "vachanamrut", String(a.number)]);
                if (a.op === "vachanamrut-quote") return run(["content", "vachanamrut", String(a.number), "--quote", ...opt("--lang", a.lang)]);
                if (a.op === "diksha") return run(["content", "diksha", String(a.number)]);
                if (a.op === "kirtan") return run(["content", "kirtan", String(a.ref)]);
                if (a.op === "sites") return run(["content", "sites"]);
                if (a.op === "pick-vato") return run(["content", "pick-vato", ...opt("--seed", a.seed), ...opt("--max-en", a.max_en)]);
                return run(["content", "search", String(a.query ?? "")]);
            },
        },
        {
            name: "bapsla_plan",
            description: "Coordinator. op=plan: turn a plain-language request (e.g. 'ravi sabha this sunday plus diwali backdrop and a charities talk on blood drive, animated') into a JSON plan of screen sets; op=run: plan and render everything (or run an edited plan via plan_json). Always show the plan to the user before op=run for multi-set requests.",
            parameters: {
                type: "object",
                properties: {
                    op: { type: "string", enum: ["plan", "run"] }, request: { type: "string" },
                    plan_json: { type: "object", description: "edited plan from op=plan (optional for op=run)" },
                    draft: { type: "boolean" }, offline: { type: "boolean" },
                },
                required: ["op"],
            },
            handler: async (a) => {
                const pre = a.offline ? ["--offline"] : [];
                if (a.op === "plan") return run([...pre, "plan", String(a.request ?? "")], 60000);
                if (a.plan_json) {
                    const { writeFileSync } = await import("node:fs");
                    const f = join(ROOT, ".cache", `plan-${Date.now()}.json`);
                    mkdirSync(join(ROOT, ".cache"), { recursive: true });
                    writeFileSync(f, JSON.stringify(a.plan_json));
                    return run([...pre, "run", "--plan", f, ...(a.draft ? ["--draft"] : [])], 2 * 60 * 60 * 1000);
                }
                return run([...pre, "run", String(a.request ?? ""), ...(a.draft ? ["--draft"] : [])], 2 * 60 * 60 * 1000);
            },
        },
        {
            name: "bapsla_finish",
            description: "Finishing & delivery. op=looks (list adjustment-layer looks), op=apply (re-finish a design with a look: temple-glow, cinematic, festive-sparkle, soft-matte, moonlight, brand-clean, none — darshan photos are masked/protected), op=package (zip screens, slides, layered PSDs, projector/stream profiles, motion + manifest for the AV team).",
            parameters: {
                type: "object",
                properties: { op: { type: "string", enum: ["looks", "apply", "package"] }, design_id: { type: "string" }, look: { type: "string" } },
                required: ["op"],
            },
            handler: (a) => a.op === "looks" ? run(["look", "list"]) :
                a.op === "apply" ? run(["look", "apply", String(a.design_id), String(a.look)]) :
                run(["deliver", String(a.design_id)], 10 * 60 * 1000),
        },
        {
            name: "bapsla_make",
            description: "Create AND render a complete screen set for a design category (one centre design + one side design shown on both side screens, right one mirrored). category: sabha | kirtan | pravachan | festival | murti | murti-classic | generic | professional. Text is minimal by default (titles only, reusable). Use photo_query to pull a topic-relevant photo from past vicharan (e.g. 'shibir'). offline=true uses only local data.",
            parameters: {
                type: "object",
                properties: {
                    category: { type: "string", enum: ["sabha", "kirtan", "pravachan", "festival", "murti", "murti-classic", "generic", "professional"] },
                    title: { type: "string" }, title_gu: { type: "string" }, subtitle: { type: "string" },
                    date: { type: "string", description: "YYYY-MM-DD" }, palette: { type: "string" }, id: { type: "string" },
                    center: { type: "string", description: "override centre layout" }, side: { type: "string", description: "override side layout" },
                    photo_query: { type: "string" }, image: { type: "string", description: "media_id or file" },
                    festival: { type: "string", description: "festival id (category=festival)" }, year: { type: "integer" },
                    topic: { type: "string" }, topic_gu: { type: "string" }, image_side: { type: "string", enum: ["left", "right"] },
                    kirtan: { type: "string", description: "anirdesh part.number" }, lyrics: { type: "boolean" },
                    background: { type: "string" }, brand: { type: "string" }, mandir: { type: "string" },
                    quote: { type: "string", description: "vato:P.N | vachanamrut:N | diksha:N" },
                    detail: { type: "boolean", description: "add captions/dates (default titles only)" },
                    look: { type: "string", description: "finishing look (config/looks.json)" },
                    animate: { type: "boolean", description: "also render animated centre MP4+GIF" },
                    draft: { type: "boolean" }, offline: { type: "boolean" },
                },
                required: ["category"],
            },
            handler: (a) => run([...(a.offline ? ["--offline"] : []), "make", a.category,
                ...opt("--title", a.title), ...opt("--title-gu", a.title_gu), ...opt("--subtitle", a.subtitle),
                ...opt("--date", a.date), ...opt("--palette", a.palette), ...opt("--id", a.id),
                ...opt("--center", a.center), ...opt("--side", a.side), ...opt("--photo-query", a.photo_query),
                ...opt("--image", a.image), ...opt("--quote", a.quote), ...opt("--background", a.background),
                ...(a.category === "festival" ? [...opt("--festival", a.festival), ...opt("--year", a.year)] : []),
                ...(a.category === "pravachan" ? [...opt("--topic", a.topic), ...opt("--topic-gu", a.topic_gu), ...opt("--image-side", a.image_side)] : []),
                ...(a.category === "kirtan" ? [...opt("--kirtan", a.kirtan), ...(a.lyrics ? ["--lyrics"] : [])] : []),
                ...(a.category === "professional" ? opt("--brand", a.brand) : []),
                ...(a.category.startsWith("murti") ? opt("--mandir", a.mandir) : []),
                ...opt("--look", a.look), ...(a.detail ? ["--detail"] : []), ...(a.animate ? ["--animate"] : []), ...(a.draft ? ["--draft"] : [])],
                30 * 60 * 1000),
        },
        {
            name: "bapsla_ravi_sabha",
            description: "Build the whole weekly Ravi Sabha pack (every screen set in running order: pre-sabha murti darshan, kirtan, lectures/katha topics, closing). Date defaults to today if Sat/Sun else next Sunday. Pass cuesheet (Ontime URL like http://host:4001/cuesheet/ or exported JSON) to take segment topics from the cue sheet — only topics are used, never speakers/times/notes. Or pass segments like 'katha:Hindu Dharma', 'lecture:Topic'.",
            parameters: {
                type: "object",
                properties: {
                    date: { type: "string" }, cuesheet: { type: "string" },
                    segments: { type: "array", items: { type: "string" } },
                    palette: { type: "string" }, animate: { type: "boolean" }, draft: { type: "boolean" }, offline: { type: "boolean" },
                },
            },
            handler: (a) => run([...(a.offline ? ["--offline"] : []), "make", "ravi-sabha", ...opt("--date", a.date),
                ...opt("--cuesheet", a.cuesheet), ...many("--segment", a.segments), ...opt("--palette", a.palette),
                ...(a.animate ? ["--animate"] : []), ...(a.draft ? ["--draft"] : [])], 60 * 60 * 1000),
        },
        {
            name: "bapsla_festival",
            description: "Festival data: op=list (ids, palettes), dates (anirdesh utsav calendar for year: dates + tithi), next (next date of festival), research (download past years' vicharan galleries for a festival).",
            parameters: {
                type: "object",
                properties: { op: { type: "string", enum: ["list", "dates", "next", "research"] }, festival: { type: "string" },
                              year: { type: "integer" }, years: { type: "array", items: { type: "integer" } } },
                required: ["op"],
            },
            skipPermission: true,
            handler: (a) => {
                if (a.op === "dates") return run(["festival", "dates", ...opt("--year", a.year)]);
                if (a.op === "next") return run(["festival", "next", String(a.festival)]);
                if (a.op === "research") return run(["festival", "research", String(a.festival),
                    ...(Array.isArray(a.years) && a.years.length ? ["--years", ...a.years.map(String)] : [])], 60 * 60 * 1000);
                return run(["festival", "list"]);
            },
        },
        {
            name: "bapsla_murti_sync",
            description: "Download daily murti darshan (all shrines) from a BAPS mandir Murti-Darshan page (default los-angeles) into the library. days=N for history, date=YYYY-MM-DD for a specific day.",
            parameters: { type: "object", properties: { mandir: { type: "string" }, days: { type: "integer" }, date: { type: "string" } } },
            handler: (a) => run(["murti", "sync", ...opt("--mandir", a.mandir), ...opt("--days", a.days), ...opt("--date", a.date)]),
        },
        {
            name: "bapsla_design_new",
            description: "Create a design spec (designs/<id>/spec.json) for a venue's full screen set with auto-picked photos/quote. Edit the spec afterwards to pin photos (slots.<slot>.media_id), focal points, or text; then call bapsla_design_render.",
            parameters: { type: "object", properties: DESIGN_FIELDS, required: ["title"] },
            handler: (a) => run(["design", "new", ...designArgs(a)]),
        },
        {
            name: "bapsla_design_render",
            description: "Render a design's screens to exact-size PNGs via headless Chrome, build a hall preview, run QA, record history. draft=true uses web-size photos (fast); final renders download full-size originals for used photos.",
            parameters: {
                type: "object",
                properties: { design_id: { type: "string" }, draft: { type: "boolean" } },
                required: ["design_id"],
            },
            handler: (a) => run(["design", "render", a.design_id, ...(a.draft ? ["--draft"] : [])], 20 * 60 * 1000),
        },
        {
            name: "bapsla_design_info",
            description: "op=layouts (available layouts and slots), list (all designs with QA status), qa (re-run QA for design_id).",
            parameters: {
                type: "object",
                properties: { op: { type: "string", enum: ["layouts", "list", "qa"] }, design_id: { type: "string" } },
                required: ["op"],
            },
            skipPermission: true,
            handler: (a) => run(a.op === "qa" ? ["design", "qa", String(a.design_id)] : ["design", a.op]),
        },
        {
            name: "bapsla_history",
            description: "Project history (append-only JSONL). op=show (filter by stream designs|library|content|canva|sessions|feedback, action, contains, limit) or op=log (record a decision/feedback/publish with a data object).",
            parameters: {
                type: "object",
                properties: {
                    op: { type: "string", enum: ["show", "log"] },
                    stream: { type: "string", enum: ["designs", "library", "content", "canva", "sessions", "feedback"] },
                    action: { type: "string" }, contains: { type: "string" }, limit: { type: "integer" },
                    data: { type: "object", description: "Payload for op=log" },
                },
                required: ["op"],
            },
            skipPermission: true,
            handler: (a) => {
                if (a.op === "log") {
                    if (!a.stream || !a.action) {
                        return { textResultForLlm: "op=log needs stream and action", resultType: "failure" };
                    }
                    return run(["history", "log", a.stream, a.action, "--data", JSON.stringify(a.data ?? {})]);
                }
                return run(["history", "show", ...opt("--stream", a.stream), ...opt("--action", a.action),
                    ...opt("--contains", a.contains), ...opt("--limit", a.limit)]);
            },
        },
    ],
    hooks: {
        onSessionStart: async () => {
            const [stats, designs] = await Promise.all([run(["library", "stats"], 30000), run(["design", "list"], 30000)]);
            let summary = "BapslaScreen project loaded (BAPS event screen design). ";
            try {
                const s = JSON.parse(stats.textResultForLlm);
                summary += `Library: ${s.images} photos from ${s.pages} vicharan pages (${s.first_date} → ${s.last_date}). `;
            } catch {
                summary += "Library not built yet — run bapsla_library_sync. ";
            }
            try {
                const d = JSON.parse(designs.textResultForLlm);
                summary += `Designs: ${d.length}${d.length ? ` (latest: ${d.slice(-3).map((x) => `${x.id} [${x.qa}]`).join(", ")})` : ""}. `;
            } catch { /* no designs yet */ }
            summary += "Use bapsla_* tools; follow .github/copilot-instructions.md devotional rules.";
            return { additionalContext: summary };
        },
        onUserPromptSubmitted: async (input) => {
            const p = String(input.prompt ?? "");
            if (!/\b(sabha|screens?|backdrop|kirtan|pravachan|katha|festival|utsav|diwali|janmashtami|purnima|jayanti|panchami|annakut|murti|darshan|charit|shibir)\b/i.test(p)) return undefined;
            const res = await run(["plan", p], 30000);
            if (res.resultType !== "success") return undefined;
            try {
                const plan = JSON.parse(res.textResultForLlm);
                if (!plan.steps?.length) return undefined;
                const lines = plan.steps.map((s, i) => `${i + 1}. ${s.category ?? s.program} ${JSON.stringify(s.args)}`).join("\n");
                return { additionalContext: `BapslaScreen coordinator suggestion (today ${plan.today}). Draft plan:\n${lines}\nRefine titles/dates with the user's wording, then use bapsla_plan op=run (plan_json) or bapsla_make / bapsla_ravi_sabha. Review every preview with the view tool before reporting.` };
            } catch { return undefined; }
        },
        onPreToolUse: async (input) => {
            const text = JSON.stringify(input.toolArgs ?? "");
            const args = input.toolArgs && typeof input.toolArgs === "object" ? input.toolArgs : {};
            const cmd = typeof args.command === "string" ? args.command : (typeof input.toolArgs === "string" ? input.toolArgs : "");
            const path = String(args.path ?? args.file_path ?? "");
            const target = String.raw`(?:history/[\w.*-]*(?:\.jsonl)?|history/?(?=[\s'";]|$)|library/index\.db)`;
            const destructive = new RegExp(String.raw`\b(?:rm|truncate|mv|shred|unlink|cp)\b[^;&|\n]*` + target +
                String.raw`|(?<!>)>\s*` + target + String.raw`|sqlite3[^;&|\n]*index\.db[^;&|\n]*\b(?:drop|delete)\b`, "i");
            const isEditTool = /^(edit|create|write|apply_patch)/i.test(input.toolName) && /history\/[\w.-]*\.jsonl$/.test(path);
            if ((cmd && destructive.test(cmd)) || isEditTool) {
                return {
                    permissionDecision: "deny",
                    permissionDecisionReason: "Recorded history (history/*.jsonl, library/index.db) is append-only. Use bapsla_history op=log.",
                };
            }
            return undefined;
        },
        onPostToolUse: async (input) => {
            if (/^bapsla_(make|ravi_sabha|design_render|plan)$/.test(input.toolName)) {
                const text = String(input.toolResult?.textResultForLlm ?? "");
                const previews = [...new Set(text.match(/designs\/[\w.-]+\/(?:pack-)?preview\.png/g) ?? [])].slice(0, 8);
                const fails = (text.match(/"level": "fail"/g) ?? []).length;
                if (previews.length) {
                    return { additionalContext: `Art-direction gate: open ${previews.join(", ")} with the view tool and critique (focal point, triptych balance, crop/head-room, contrast, clutter) before reporting.${fails ? ` ${fails} QA fail(s) must be fixed.` : ""}` };
                }
            }
            if (/canva/i.test(input.toolName)) {
                const result = input.toolResult?.textResultForLlm ?? "";
                appendHistory("canva", "tool-call", {
                    tool: input.toolName,
                    args: JSON.stringify(input.toolArgs ?? {}).slice(0, 600),
                    result_excerpt: String(result).slice(0, 600),
                });
            }
            return undefined;
        },
    },
});

await session.log("bapsla-screen tools ready", { ephemeral: true });
