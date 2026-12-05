#!/usr/bin/env node
// For reference provenance only: render the entire archive independently of live ERP.
const fs = require("node:fs");
const path = require("node:path");
const { pathToFileURL } = require("node:url");
const { createHash } = require("node:crypto");
const where = path.join(process.env.HOME, ".cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules");
const { chromium } = require(process.env.FORMULA_PLAYWRIGHT || path.join(where, "playwright"));
const { PNG } = require(path.join(where, "pngjs"));
const base = path.join(__dirname, "../..");
const archive = path.join(base, "design", "Formula_Atlas_Redesign_Package");
const addon = path.join(base, "odoo-atlas/addons/formula_atlas_exact/reference");
const dir = path.join(base, "evidence/private/atlas/exact-comparison");
fs.mkdirSync(dir, { recursive: true });
const source = JSON.parse(fs.readFileSync(path.join(archive, "coverage_matrix.json")));
const hash = (f) => createHash("sha256").update(fs.readFileSync(f)).digest("hex");
async function main() {
    const { default: match } = await import(pathToFileURL(path.join(where, "pixelmatch/index.js")));
    const browser = await chromium.launch();
    const result = [];
    try {
        for (const group of [source.filter(x => x.device === "mobile"), source.filter(x => x.device !== "mobile")]) {
            if (!group.length) continue;
            const mobile = group[0].device === "mobile";
            const ctx = await browser.newContext({
                viewport: { width: mobile ? 390 : 1440, height: mobile ? 844 : 1000 },
                deviceScaleFactor: mobile ? 1.5 : 1, reducedMotion: "reduce", colorScheme: "light",
            });
            const page = await ctx.newPage();
            for (const row of group) {
                const origin = path.join(archive, row.html);
                const file = path.join(addon, path.basename(row.html));
                const png = PNG.sync.read(fs.readFileSync(path.join(archive, row.image)));
                await page.goto(pathToFileURL(file).href, { waitUntil: "load" });
                await page.evaluate(() => document.fonts.ready);
                const fullPage = png.height > (mobile ? 1266 : 1000);
                const img = PNG.sync.read(await page.screenshot({ fullPage, animations: "disabled" }));
                const dimMatch = png.width === img.width && png.height === img.height;
                const height = Math.min(png.height, img.height);
                const pct = png.width === img.width ? Number((100 * match(png.data.subarray(0, png.width * height * 4),
                    img.data.subarray(0, img.width * height * 4), null, img.width, height,
                    {threshold: .08, includeAA: false}) / (height * img.width)).toFixed(3)) : null;
                result.push({id: row.id, byteMatch: hash(origin) === hash(file), dimMatch,
                    reference: [png.width, png.height], current: [img.width, img.height], differencePercent: pct});
            }
            await ctx.close();
        }
    } finally {
        await browser.close();
        fs.writeFileSync(path.join(dir, "archive-94.json"), JSON.stringify(result, null, 2) + "\n");
    }
    console.log(JSON.stringify({
        expected: source.length, rendered: result.length,
        byteMatches: result.filter(r => r.byteMatch).length,
        equalDimensions: result.filter(r => r.dimMatch).length,
    }));
    if (result.length !== source.length || result.some(r => !r.byteMatch)) process.exitCode = 1;
}
main().catch(error => { console.error(error.message); process.exitCode = 1; });
