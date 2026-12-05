#!/usr/bin/env node
// Render sanitized HTML responses obtained from real forms, without doing another write.
const fs = require("node:fs");
const path = require("node:path");
const assert = require("node:assert/strict");
const { pathToFileURL } = require("node:url");
const dep = path.join(process.env.HOME, ".cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules");
const { chromium } = require(process.env.FORMULA_PLAYWRIGHT || path.join(dep, "playwright"));
const { PNG } = require(path.join(dep, "pngjs"));
const root = path.resolve(__dirname, "../..");
const samples = path.join(root, "evidence/private/atlas/workflow-snapshots");
const out = path.join(root, "evidence/private/atlas/exact-comparison");
const archive = path.join(root, "design/Formula_Atlas_Redesign_Package");
const origin = "http://127.0.0.1:8072";

async function registrationLayout(page) {
    return page.evaluate(() => {
        const bounds = selector => [...document.querySelectorAll(selector)].map(node => {
            const { x, y, width, height } = node.getBoundingClientRect();
            return { x, y, width, height };
        });
        return { notice: bounds("main .notice"), cards: bounds("main .course"), dialog: bounds("main .dialog") };
    });
}

function sameRegistrationLayout(reference, live, id) {
    for (const key of Object.keys(reference)) {
        assert.equal(live[key].length, reference[key].length, id + " " + key + " count");
        for (const [i, box] of reference[key].entries()) {
            for (const [side, value] of Object.entries(box))
                assert.equal(live[key][i][side], value,
                    `${id} ${key} ${i + 1} ${side}: ${live[key][i][side]} vs ${value}`);
        }
    }
}

async function main() {
    const { default: compare } = await import(pathToFileURL(path.join(dep, "pixelmatch/index.js")));
    const browser = await chromium.launch();
    const rows = [];
    const context = await browser.newContext({
        viewport: { width: 1440, height: 1000 }, reducedMotion: "reduce", locale: "mn-MN",
        timezoneId: "Asia/Ulaanbaatar",
    });
    try {
        for (const file of fs.readdirSync(samples).sort()) {
            if (!file.endsWith(".html")) continue;
            const id = file.slice(0, -5);
            const html = fs.readFileSync(path.join(samples, file), "utf8");
            assert.ok(html.includes('data-atlas-screen="' + id + '"'));
            const page = await context.newPage();
            const route = origin + "/__atlas-form-response/" + id;
            await page.route(route, async intercepted => intercepted.fulfill({
                status: 200, contentType: "text/html; charset=utf-8", body: html,
            }));
            await page.goto(route);
            await page.evaluate(() => document.fonts.ready);
            const firstStyle = await page.locator("style").first().textContent();
            const refHtml = fs.readFileSync(path.join(archive, "html", id + ".html"), "utf8");
            assert.ok(firstStyle.startsWith(refHtml.match(/<style>([\s\S]*?)<\/style>/)[1]));
            let registrationGeometry;
            if (id.startsWith("S05")) {
                const reference = await context.newPage();
                await reference.goto(pathToFileURL(path.join(archive, "html", id + ".html")).href);
                await reference.evaluate(() => document.fonts.ready);
                registrationGeometry = { reference: await registrationLayout(reference), live: await registrationLayout(page) };
                if (process.env.ATLAS_VERIFY_REGISTRATION_LAYOUT === "1") {
                    sameRegistrationLayout(registrationGeometry.reference, registrationGeometry.live, id);
                    registrationGeometry.checked = true;
                }
                await reference.close();
            }
            const png = PNG.sync.read(await page.screenshot({ path: path.join(out, id + "-workflow-response.png"), animations: "disabled" }));
            const ref = PNG.sync.read(fs.readFileSync(path.join(archive, "images", id + ".png")));
            const diff = new PNG({ width: png.width, height: png.height });
            assert.equal(png.width, ref.width);
            assert.equal(png.height, ref.height);
            const different = compare(ref.data, png.data, diff.data, png.width, png.height, { threshold: .08, includeAA: false });
            fs.writeFileSync(path.join(out, id + "-workflow-diff.png"), PNG.sync.write(diff));
            rows.push({ id, ok: true, route: "HTTP workflow response", cssMatch: true,
                registrationGeometry, againstPng: +(100 * different / png.width / png.height).toFixed(3) });
            await page.close();
        }
    } finally {
        await browser.close();
        fs.writeFileSync(path.join(out, "results-workflow-responses.json"), JSON.stringify(rows, null, 2) + "\n");
    }
    console.log("Captured", rows.length, "authorized workflow responses against the ZIP references");
}
main().catch(error => { console.error(error.message); process.exitCode = 1; });
