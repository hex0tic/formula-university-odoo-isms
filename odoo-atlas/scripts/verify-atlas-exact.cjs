#!/usr/bin/env node
/* Compare source layout with live Atlas at original widths and pixel scale.
   The report contains differences, not a claim that live records equal fictional mock data. */
const assert = require("node:assert/strict");
const crypto = require("node:crypto");
const fs = require("node:fs");
const path = require("node:path");
const { pathToFileURL } = require("node:url");
const deps = path.join(process.env.HOME, ".cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules");
const { chromium } = require(process.env.FORMULA_PLAYWRIGHT || path.join(deps, "playwright"));
const { PNG } = require(path.join(deps, "pngjs"));
const ODOO = "http://127.0.0.1:8072";
const root = path.resolve(__dirname, "../..");
const pkg = path.join(root, "design/Formula_Atlas_Redesign_Package");
const out = path.join(root, "evidence/private/atlas/exact-comparison");
fs.mkdirSync(out, { recursive: true });
const timetable = "/my/campus/schedule" + (process.env.ATLAS_REFERENCE_DATA === "1" ? "?week=2026-12-07" : "");
const recordFile = path.join(root, "evidence/private/atlas/exact-presentation-records.json");
const fixtureRecord = process.env.ATLAS_REFERENCE_DATA === "1" && fs.existsSync(recordFile)
    ? JSON.parse(fs.readFileSync(recordFile, "utf8")).incident_detail : null;
const dbChoices = [
    ["A01", "/web/login"], ["A01M", "/web/login"], ["A02", "/web/login/totp", "ciso"],
    ["W01", "/university"], ["W01M", "/university"], ["W02", "/university/programs"],
    ["W02A", "/university/programs?q=unmatched-course-text"], ["W03", "/university/programs/cybersecurity"],
    ["W04", "/university/admissions"], ["W05", "/university/admissions/apply"], ["W05M", "/university/admissions/apply"],
    ["W07", "/university/admissions/status"], ["W09", "/university/news"], ["W10", "/university/programs/unmatched-program"],
    ["S01", "/my/campus", "student"], ["S01M", "/my/campus", "student"], ["S02", timetable, "student"],
    ["S02M", timetable, "student"], ["S03", "/my/campus/grades", "student"],
    ["S04", "/my/campus/attendance", "student"], ["S05", "/my/campus/register", "student"],
    ["S06", "/my/campus/requests", "student"], ["S07", "/my/campus/notifications", "student"],
    ["S08", "/my/campus/transcript", "student"], ["S09", "/my/campus/incidents", "student"],
    ["S10", "/my/campus/settings", "student"], ["S13M", "/my/campus/more", "student"],
    ["S05C", "/my/campus/register?confirm=999999", "student"],
    ["P01", "/my/campus/learning", "student"], ["P02", "/my/campus-finance", "student"],
    ["S10M", "/my/campus/settings", "student"],
    ["T01", "/campus/teacher", "teacher"], ["T01M", "/campus/teacher", "teacher"],
    ["T02", "/campus/teacher/offerings/" + (process.env.ATLAS_REFERENCE_DATA === "1" ? 37 : 36), "teacher"],
    ["T03", process.env.ATLAS_ATTENDANCE_URL || "/campus/teacher/sessions/11", "teacher"],
    ["T03M", process.env.ATLAS_ATTENDANCE_URL || "/campus/teacher/sessions/11", "teacher"],
    ["T04", process.env.ATLAS_GRADE_URL || "/campus/teacher/grades/38", "teacher"],
    ["T04A", process.env.ATLAS_GRADE_URL || "/campus/teacher/grades/38", "teacher"],
    ["T05", "/campus/teacher/notifications", "teacher"], ["T06", "/campus/teacher", "student"],
    ["T07", "/my/campus/incidents", "teacher"], ["T08", "/campus/teacher/settings", "teacher"],
    ["T09M", "/campus/teacher/more", "teacher"],
    ["I01", "/atlas/sentinel/I01", "ciso"], ["I01D", "/atlas/sentinel/I01D", "ciso"], ["I01M", "/atlas/sentinel/I01", "ciso"],
    ...Array.from({length: 16}, (_, k) => k + 2).map(n => ["I" + String(n).padStart(2, "0"), "/atlas/sentinel/I" + String(n).padStart(2, "0"), n === 14 ? "integration" : "ciso"]),
    ["I02A", "/atlas/sentinel/I02?id=" + (process.env.ATLAS_INCIDENT_DETAIL_ID || fixtureRecord || "21"), "ciso"], ["I18", "/atlas/sentinel/I18", "ciso"],
    ["I20M", "/atlas/sentinel/I20M", "ciso"],
    ...Array.from({length: 7}, (_, k) => k + 1).map(n => ["O0" + n, "/atlas/operations/O0" + n, "reviewer"]),
    ["O02A", "/atlas/operations/O02?confirmation=reject", "reviewer"],
];
const filters = process.argv.slice(2);
function totp(secret) {
    const alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567";
    const bits = [...secret.toUpperCase().replace(/[^A-Z2-7]/g, "")].map(c => alphabet.indexOf(c).toString(2).padStart(5, "0")).join("");
    const key = Buffer.from((bits.match(/.{8}/g) || []).map(chunk => parseInt(chunk, 2)));
    const count = Buffer.alloc(8);
    count.writeBigUInt64BE(BigInt(Math.floor(Date.now() / 30000)));
    const hash = crypto.createHmac("sha1", key).update(count).digest();
    return String((hash.readUInt32BE(hash.at(-1) & 15) & 0x7fffffff) % 1000000).padStart(6, "0");
}
function data(file) {
    return JSON.parse(fs.readFileSync(path.join(root, "evidence/private", file + ".json")));
}
const accounts = { ...data("classroom-case-credentials"), ...data("classroom-mfa-credentials") };
const referenceAccounts = path.join(root, "evidence/private/atlas/exact-presentation-accounts.json");
if (fs.existsSync(referenceAccounts)) {
    const fixture = JSON.parse(fs.readFileSync(referenceAccounts));
    accounts.integration = fixture.reference_integration;
    if (process.env.ATLAS_REFERENCE_DATA === "1") {
        accounts.student = fixture.reference_student;
        accounts.teacher = fixture.reference_teacher;
    }
}
async function login(page, who, mfaOnly = false, entry = null) {
    const account = accounts[who];
    const target = { student: "/my/campus", teacher: "/campus/teacher", ciso: "/atlas/sentinel", reviewer: "/atlas/operations", integration: "/atlas/sentinel/I14" }[who];
    await page.goto(ODOO + (entry || "/web/login?redirect=" + encodeURIComponent(target)), { waitUntil: "domcontentloaded" });
    await page.locator('input[name="login"]').fill(account.login);
    await page.locator('input[name="password"]').fill(account.password);
    await page.locator('form:has(input[name="password"]) button[type="submit"]').first().click();
    if (account.secret) {
        await page.locator('input[name="totp_token"]').waitFor();
        if (mfaOnly) return;
        await page.locator('input[name="totp_token"]').fill(totp(account.secret));
        await page.locator('form:has(input[name="totp_token"]) button[type="submit"]').first().click();
    }
    await page.waitForURL(url => !url.pathname.startsWith("/web/login"));
}

async function verifyEntryPoints(browser) {
    const guest = await browser.newPage();
    await guest.goto(ODOO + "/");
    assert.equal(new URL(guest.url()).pathname, "/university");
    assert.equal(await guest.locator("body").getAttribute("data-atlas-screen"), "W01");
    await guest.close();
    for (const [role, screen] of [["student", "S01"], ["teacher", "T01"], ["ciso", "I01"], ["reviewer", "O01"]]) {
        const page = await browser.newPage();
        await login(page, role, false, "/odoo");
        await page.locator(`body[data-atlas-screen="${screen}"]`).waitFor();
        if (role === "ciso") {
            await page.locator('.sidebar a[href="/atlas/sentinel/I01"][aria-current="page"]').waitFor();
            await page.locator('.sidebar a[href="/atlas/sentinel/I02"]').waitFor();
            await page.locator('.sidebar a[href="/atlas/sentinel/I04"]').waitFor();
            assert.equal(await page.locator('.sidebar a[href="/atlas/sentinel/I14"]').count(), 0);
        }
        if (role === "reviewer") await page.locator('.sidebar a[href="/atlas/operations/O02"]').waitFor();
        if (["student", "teacher"].includes(role)) {
            await page.goto(ODOO + "/my");
            assert.equal(await page.locator("body").getAttribute("data-atlas-screen"), screen);
            const forbidden = await page.goto(ODOO + "/atlas/sentinel/I05");
            assert.ok([403, 404].includes(forbidden.status()));
        } else {
            const xmlid = role === "ciso" ? "university_isms.menu_isms_assets" : "campus_university.menu_course";
            const expected = role === "ciso" ? "I05" : "O04";
            const api = await page.request.get(ODOO + "/web/webclient/load_menus/atlas-entry-verification");
            assert.equal(api.status(), 200);
            const menus = Object.values(await api.json());
            const item = menus.find(menu => menu.xmlid === xmlid);
            assert.ok(item?.atlasRoute, "Missing route for " + xmlid);
            if (role === "ciso") {
                assert.ok(!menus.some(menu => menu.atlasRoute === "/atlas/sentinel/I14"));
            }
            const errors = [];
            page.on("pageerror", error => errors.push(error.message));
            await page.goto(ODOO + "/odoo/action-" + item.actionID + "?atlas_native=1");
            await page.locator(".o_web_client").waitFor();
            const nav = page.locator(".o_main_navbar");
            await nav.waitFor({ timeout: 12000 });
            const menu = page.locator(`[data-menu-xmlid="${xmlid}"][href]`);
            if (await menu.count()) assert.equal(await menu.first().getAttribute("href"), item.atlasRoute);
            const workspace = page.locator(".atlas-desktop-nav");
            await workspace.waitFor();
            const itemButton = workspace.getByRole("button", { name: item.name, exact: true });
            const ancestors = [];
            for (let node = item; node;) {
                node = menus.find(candidate => candidate.id !== "root" && candidate.children.includes(node.id));
                if (node) ancestors.unshift(node);
            }
            for (const parent of ancestors) {
                const summary = workspace.locator("summary").getByText(parent.name, { exact: true }).first();
                if (await summary.count() && await summary.isVisible() &&
                    !await summary.evaluate(node => node.closest("details").open)) await summary.click();
            }
            await itemButton.first().click({ timeout: 10000 });
            await page.waitForURL(url => url.pathname.endsWith(expected));
            await page.locator(`body[data-atlas-screen="${expected}"]`).waitFor();
            assert.deepEqual(errors, []);
            await page.goto(ODOO + "/odoo/action-" + item.actionID);
            assert.equal(await page.locator("body").getAttribute("data-atlas-screen"), expected);
        }
        console.log("PASS Atlas entry and authorized navigation:", role);
        await page.close();
    }
}
async function metrics(page) {
    return page.evaluate(() => {
        const rect = (sel) => {
            const node = document.querySelector(sel);
            if (!node) return null;
            const box = node.getBoundingClientRect();
            const style = getComputedStyle(node);
            return { x: +box.x.toFixed(2), y: +box.y.toFixed(2), width: +box.width.toFixed(2),
                height: +box.height.toFixed(2), background: style.backgroundColor, color: style.color,
                radius: style.borderRadius, fontSize: style.fontSize, fontFamily: style.fontFamily };
        };
        return Object.fromEntries(["body", ".app", ".sidebar", ".topbar", ".webnav", ".webhero",
            ".loginside", ".loginform", "h1", ".hero", ".metrics", ".bottomnav",
            ".drawer", ".dialog"].map(sel => [sel, rect(sel)]));
    });
}
async function capture(page, dest, clip = null) {
    await page.evaluate(() => document.fonts.ready);
    await page.screenshot({ path: dest, animations: "disabled", ...(clip ? { clip } : {}) });
}
async function comparePixels(fileA, fileB, diffPath) {
    const { default: match } = await import(pathToFileURL(path.join(deps, "pixelmatch/index.js")));
    const first = PNG.sync.read(fs.readFileSync(fileA));
    const second = PNG.sync.read(fs.readFileSync(fileB));
    if (first.width !== second.width || first.height !== second.height) return null;
    const diff = new PNG({ width: first.width, height: first.height });
    const pixels = match(first.data, second.data, diff.data, first.width, first.height, { threshold: .08, includeAA: false });
    if (diffPath) fs.writeFileSync(diffPath, PNG.sync.write(diff));
    return Number((100 * pixels / first.width / first.height).toFixed(3));
}
const hash = s => crypto.createHash("sha256").update(s).digest("hex");

async function main() {
    const browser = await chromium.launch({ headless: true });
    const liveContexts = new Map();
    const results = [];
    try {
        if (process.env.ATLAS_VERIFY_ENTRY_ONLY === "1") {
            await verifyEntryPoints(browser);
            return;
        }
        for (const [id, url, who] of dbChoices.filter(([id]) => filters.length === 0 || filters.includes(id))) {
            const mobile = id.endsWith("M");
            const expected = PNG.sync.read(fs.readFileSync(path.join(pkg, "images", id + ".png")));
            const viewport = { width: mobile ? 390 : 1440, height: mobile ? 844 : 1000 };
            const options = { viewport, deviceScaleFactor: mobile ? 1.5 : 1, locale: "mn-MN", colorScheme: "light",
                timezoneId: "Asia/Ulaanbaatar", reducedMotion: "reduce", serviceWorkers: "block" };
            const refCtx = await browser.newContext(options);
            const key = id === "A02" ? "mfaOnly" : (who || "guest") + String(mobile);
            let ctx = liveContexts.get(key);
            let live = null;
            try {
                if (!ctx) {
                    ctx = await browser.newContext(options);
                    liveContexts.set(key, ctx);
                }
                const ref = await refCtx.newPage();
                ref.setDefaultTimeout(12000);
                live = await ctx.newPage();
                live.setDefaultTimeout(12000);
                let firstStatus;
                const errors = [];
                live.on("pageerror", error => errors.push(error.message));
                if (who && !(await ctx.cookies()).some(c => c.name === "session_id" && ctx._authenticated)) {
                    await login(live, who, id === "A02");
                    ctx._authenticated = true;
                }
                if (id === "I18") {
                    // Capture the actual loading response before its deliberate
                    // navigation, then prove the normal target resolves.
                    const response = await ctx.request.get(ODOO + url);
                    firstStatus = response.status();
                    assert.ok((await response.text()).includes('data-atlas-screen="I18"'));
                    await live.route("**/atlas/sentinel/I18", async intercepted => {
                        const raw = (await response.text()).replace(/<meta[^>]*http-equiv="refresh"[^>]*>/i, "");
                        await intercepted.fulfill({ response, body: raw });
                    });
                    await live.goto(ODOO + url, { waitUntil: "domcontentloaded" });
                } else if (id !== "A02") {
                    const resp = await live.goto(ODOO + url, { waitUntil: "domcontentloaded" });
                    firstStatus = resp.status();
                } else {
                    firstStatus = 200;
                    assert.ok(live.url().includes("/totp"));
                }
                const route = new URL(live.url()).pathname;
                if (id === "T04A") {
                    await live.locator('#atlas-grade-request input[name="score"]').fill("87");
                    await live.locator('#atlas-grade-request textarea[name="reason"]').fill("Шалгалтын бодит илгээх үйлдлийн браузерын үзүүлэн.");
                    // The form's real listener runs before this bubbling listener.
                    // Always exercise the pending UI without an extra write.
                    await live.evaluate(() => document.addEventListener("submit", event => {
                        if (event.target.id === "atlas-grade-request") event.preventDefault();
                    }, {once: true}));
                    await live.locator('#atlas-grade-request button[type="submit"]').click();
                    const pendingState = await live.evaluate(() => {
                        const form = document.querySelector("#atlas-grade-request");
                        const pending = form.querySelector("[data-faculty-grade-pending]");
                        const bounds = pending.getBoundingClientRect();
                        return { busy: form.getAttribute("aria-busy"), hidden: pending.hidden,
                            visible: bounds.width > 0 && bounds.height > 0,
                            disabled: form.querySelector('button[type="submit"]').disabled };
                    });
                    assert.deepEqual(pendingState, { busy: "true", hidden: false, visible: true, disabled: true });
                }
                const liveClass = await live.locator("body").getAttribute("data-atlas-screen");
                assert.ok(liveClass, `Missing ZIP template on ${route}`);
                const allowed = mobile ? [id, id.slice(0, -1)] : [id];
                if (id === "I01D") allowed.push("I01");
                if (id === "T04A") allowed.push("T04");
                assert.ok(allowed.includes(liveClass), `Expected ${id}, rendered ${liveClass}`);
                if (id === "A02") {
                    assert.ok(await live.locator('input[name="csrf_token"]').count() > 0);
                }
                await ref.goto(pathToFileURL(path.join(pkg, "html", id + ".html")).href);
                const referenceStyle = await ref.locator("style").first().textContent();
                const liveStyle = await live.locator("style").first().textContent();
                const cssMatch = hash(referenceStyle) === hash(liveStyle) || liveStyle.startsWith(referenceStyle);
                assert.ok(cssMatch, "Reference stylesheet mismatch");
                const referenceMetrics = await metrics(ref);
                const liveMetrics = await metrics(live);
                const clip = id === "W01" || id === "W01M" ? null : { x: 0, y: 0, width: viewport.width, height: viewport.height };
                const refImg = path.join(out, id + "-repaint.png");
                const liveImg = path.join(out, id + "-live.png");
                if (clip) {
                    await capture(ref, refImg, clip);
                    await capture(live, liveImg, clip);
                } else {
                    await ref.screenshot({ path: refImg, fullPage: true, animations: "disabled" });
                    await live.screenshot({ path: liveImg, fullPage: true, animations: "disabled" });
                }
                const artifact = path.join(pkg, "images", id + ".png");
                const rePaintDiffer = await comparePixels(artifact, refImg);
                let pixelsDiffer = await comparePixels(refImg, liveImg, path.join(out, id + "-diff.png"));
                const dimensions = file => {
                    const png = fs.readFileSync(file);
                    return [png.readUInt32BE(16), png.readUInt32BE(20)];
                };
                const liveDimensions = dimensions(liveImg);
                const zipDimensionsMatch = liveDimensions[0] === expected.width && liveDimensions[1] === expected.height;
                const localRenderDimensionsMatch = pixelsDiffer !== null;
                let againstPng = await comparePixels(artifact, liveImg, path.join(out, id + "-png-diff.png"));
                if ((pixelsDiffer === null || againstPng === null) && clip === null) {
                    const referenceViewport = path.join(out, id + "-reference-viewport.png");
                    const liveViewport = path.join(out, id + "-live-viewport.png");
                    const artifactViewport = path.join(out, id + "-zip-viewport.png");
                    const box = {x: 0, y: 0, ...viewport};
                    await capture(ref, referenceViewport, box);
                    await capture(live, liveViewport, box);
                    const pixels = PNG.sync.read(fs.readFileSync(liveViewport));
                    const crop = new PNG({ width: expected.width, height: pixels.height });
                    expected.data.copy(crop.data, 0, 0, crop.data.length);
                    fs.writeFileSync(artifactViewport, PNG.sync.write(crop));
                    if (pixelsDiffer === null) pixelsDiffer = await comparePixels(referenceViewport, liveViewport, path.join(out, id + "-diff.png"));
                    if (againstPng === null) againstPng = await comparePixels(artifactViewport, liveViewport, path.join(out, id + "-png-diff.png"));
                }
                const expectedColor = referenceMetrics.body.background;
                assert.equal(liveMetrics.body.background, expectedColor);
                let checkedRiskPalette = false;
                let checkedAdmissionsLayout = false;
                let checkedSentinelChart = false;
                if (id === "W04") {
                    const layout = page => page.locator(
                        ".two > *, .two label, .two label input, .two label textarea, .two > :last-child > .btn, footer"
                    ).evaluateAll(nodes => nodes.map(node => {
                        const {x, y, width, height} = node.getBoundingClientRect();
                        return [x, y, width, height];
                    }));
                    const expected = await layout(ref);
                    const actual = await layout(live);
                    assert.equal(actual.length, expected.length, "Unexpected admissions controls");
                    actual.forEach((box, index) => box.forEach((n, axis) =>
                        assert.ok(Math.abs(n - expected[index][axis]) < 1.5,
                            `Admissions layout item ${index} axis ${axis}: ${n} vs ${expected[index][axis]}`)));
                    assert.equal(await live.locator("#fu-inquiry input[name=program]").count(), 0);
                    assert.equal(await live.locator("#fu-inquiry label").count(), 3);
                    const selected = await live.goto(ODOO + url + "?program=cybersecurity#fu-inquiry");
                    assert.equal(selected.status(), 200);
                    assert.equal(await live.locator("#fu-inquiry input[type=hidden][name=program]").inputValue(), "cybersecurity");
                    assert.match(await live.locator("#fu-inquiry > p").textContent(), /Кибер аюулгүй байдал/);
                    checkedAdmissionsLayout = true;
                }
                if (process.env.ATLAS_VERIFY_RISK_MATRIX === "1" && ["I01", "I01D", "I01M", "I03"].includes(id)) {
                    const heat = page => page.locator(".heat .heatcell").evaluateAll(nodes =>
                        nodes.map(node => getComputedStyle(node).backgroundColor));
                    assert.deepEqual(await heat(live), await heat(ref), id + " heatmap palette");
                    const cells = await live.locator(".heat a.heatcell").evaluateAll(nodes =>
                        nodes.map(node => ({x: new URL(node.href).searchParams.get("impact"),
                            y: new URL(node.href).searchParams.get("likelihood"), name: node.title,
                            level: node.getAttribute("data-risk-level")})));
                    assert.equal(cells.length, 25);
                    for (const [i, cell] of cells.entries()) {
                        assert.equal(+cell.x, i % 5 + 1);
                        assert.equal(+cell.y, Math.floor(i / 5) + 1);
                        assert.ok(["low", "medium", "high"].includes(cell.level));
                        assert.ok(cell.name.includes("Бодлогын түвшин"));
                    }
                    checkedRiskPalette = true;
                }
                let pairedFilters;
                let checkedFilters = false;
                if (["S05", "S05C", "I02", "I02A", "I05", "O03", "O04", "T02"].includes(id)) {
                    const measure = page => page.locator("main .filters").first().locator(".filter").evaluateAll(nodes =>
                        nodes.map(node => {
                            const rect = node.getBoundingClientRect();
                            return { width: rect.width, height: rect.height, x: rect.x,
                                label: node.childNodes[0]?.textContent.trim() };
                        }));
                    pairedFilters = { reference: await measure(ref), live: await measure(live) };
                    if (process.env.ATLAS_VERIFY_FILTER_GEOMETRY === "1") {
                        assert.equal(pairedFilters.live.length, pairedFilters.reference.length, id + " filter count");
                        for (const [index, sample] of pairedFilters.reference.entries()) {
                            const actual = pairedFilters.live[index];
                            assert.ok(Math.abs(actual.width - sample.width) <= 1, id + " filter width");
                            assert.ok(Math.abs(actual.height - sample.height) <= 1, id + " filter height");
                            assert.ok(Math.abs(actual.x - sample.x) <= 1, id + " filter position");
                        }
                        if (id === "I02") {
                            const severity = live.locator('select[name="severity"]');
                            await severity.selectOption("high");
                            await live.waitForURL(url => url.searchParams.get("severity") === "high");
                            await live.locator(".atlas-reference-option").getByText("Өндөр", {exact: true}).waitFor();
                            await live.goto(ODOO + url);
                        }
                        checkedFilters = true;
                    }
                }
                let pairedTables;
                let checkedTables = false;
                if (["I02", "I02A", "I03", "I04", "I05", "I07", "I14", "I15", "I16", "O03", "O04", "T02", "S03", "S04"].includes(id)) {
                    const measure = page => page.locator("main .tablewrap table").first().evaluate(table => {
                        const header = table.tHead.rows[0];
                        const rect = table.getBoundingClientRect();
                        return {
                            y: rect.y, width: rect.width,
                            columns: [...header.cells].map(cell => cell.getBoundingClientRect().width),
                            rows: [...table.tBodies[0].rows].slice(0, 5).map(row => row.getBoundingClientRect().height),
                        };
                    });
                    pairedTables = { reference: await measure(ref), live: await measure(live) };
                    if (process.env.ATLAS_VERIFY_TABLE_GEOMETRY === "1") {
                        const { reference, live } = pairedTables;
                        assert.equal(live.columns.length, reference.columns.length, id + " column count");
                        assert.ok(Math.abs(live.y - reference.y) <= 2.5, id + " reference table position");
                        for (const [index, width] of reference.columns.entries()) {
                            assert.ok(Math.abs(live.columns[index] - width) <= 1.5, id + " reference column width");
                        }
                        for (const [index, height] of reference.rows.entries()) {
                            if (live.rows[index] !== undefined)
                                assert.ok(Math.abs(live.rows[index] - height) <= .75, id + " reference row height");
                        }
                        checkedTables = true;
                    }
                }
                const anchored = [];
                for (const part of [".sidebar", ".topbar", ".webnav", ".loginside", ".bottomnav", ".drawer", ".dialog"]) {
                    const expectedPart = referenceMetrics[part];
                    const actualPart = liveMetrics[part];
                    if (!expectedPart?.width || !expectedPart.height) continue;
                    assert.ok(actualPart?.width && actualPart.height, part + " missing or hidden");
                    assert.equal(actualPart.background, expectedPart.background, part + " palette");
                    assert.equal(actualPart.radius, expectedPart.radius, part + " border radius");
                    assert.ok(Math.abs(actualPart.x - expectedPart.x) < 1.5, part + " horizontal position");
                    assert.ok(Math.abs(actualPart.width - expectedPart.width) < 1.5, part + " width");
                    anchored.push(part);
                }
                if (process.env.ATLAS_VERIFY_RISK_MATRIX === "1" && ["I01", "I01D", "I01M"].includes(id)) {
                    const ink = page => page.locator("main .metric strong").evaluateAll(
                        nodes => nodes.map(node => getComputedStyle(node).color));
                    assert.deepEqual(await ink(live), await ink(ref), id + " metric text colors");
                    const layout = page => page.locator(".chart, .chartgrid, .chartcol, .chartcol span").evaluateAll(nodes =>
                        nodes.map(node => {
                            const {x, y, width, height} = node.getBoundingClientRect();
                            const bar = node.tagName === "SPAN";
                            const css = getComputedStyle(node);
                            return {box: bar ? [x, width, y + height] : [x, y, width, height],
                                paint: [css.backgroundColor, css.backgroundImage, css.borderRadius]};
                        }));
                    const expected = await layout(ref);
                    const actual = await layout(live);
                    assert.equal(actual.length, expected.length, id + " chart grid and seven slots");
                    for (const [index, item] of actual.entries()) {
                        assert.deepEqual(item.paint, expected[index].paint, id + " chart colors and corner radius");
                        for (const [axis, n] of item.box.entries())
                            assert.ok(Math.abs(n - expected[index].box[axis]) < 1.5,
                                `${id} chart item ${index} axis ${axis}: ${n} vs ${expected[index].box[axis]}`);
                    }
                    const bars = await live.locator(".chartcol").evaluateAll(nodes => nodes.map(node => ({
                        height: parseFloat(node.querySelector("span").style.height),
                        count: Number(node.title.match(/(\d+) зөрчил$/)?.[1]),
                    })));
                    const maxCount = Math.max(...bars.map(bar => bar.count), 1);
                    const sourcePeak = await ref.locator(".chartcol span").evaluateAll(
                        nodes => Math.max(...nodes.map(node => parseFloat(node.style.height))));
                    assert.ok(bars.every(bar => Math.abs(bar.height - bar.count * sourcePeak / maxCount) < .01));
                    checkedSentinelChart = true;
                }
                if (process.env.ATLAS_VERIFY_FILTER_GEOMETRY === "1" && ["S05", "S05C"].includes(id)) {
                    const bounds = page => page.locator("main .course").evaluateAll(nodes =>
                        nodes.map(node => {
                            const rect = node.getBoundingClientRect();
                            return [rect.x, rect.y, rect.width, rect.height];
                        }));
                    const actual = await bounds(live);
                    const sample = await bounds(ref);
                    assert.equal(actual.length, sample.length, id + " visible card count");
                    for (const [i, box] of sample.entries()) {
                        for (const [dimension, value] of box.entries()) {
                            assert.ok(Math.abs(actual[i][dimension] - value) <= 2.5,
                                `${id} card ${i + 1} dimension ${dimension}: ${actual[i][dimension]} vs ${value}`);
                        }
                    }
                }
                if (process.env.ATLAS_VERIFY_REGISTRATION_KEYS === "1" && id === "S05") {
                    const search = live.locator('form.filters input[name="q"]');
                    await search.fill("");
                    const go = live.locator('.campus-catalog-pager a[rel="next"]');
                    await go.click();
                    await live.waitForURL(url => url.searchParams.get("page") === "2");
                    const page2 = new URL(live.url()).searchParams.get("page");
                    assert.equal(page2, "2");
                    const registrationURL = new URL(live.url());
                    // A page may contain only courses the fixture student has already taken.
                    // The HTTP workflow separately exercises a real available offering from page 2.
                    const available = async () => live.locator('.course a[href*="confirm="]').first().getAttribute("href", {timeout: 500});
                    let target = await available().catch(() => null);
                    if (!target) {
                        await live.goto(ODOO + "/my/campus/register");
                        target = await available();
                    }
                    registrationURL.searchParams.set("confirm", new URL(target, ODOO).searchParams.get("confirm"));
                    await live.goto(registrationURL.href);
                    const dialog = live.getByRole("dialog", { name: "Хичээлд бүртгүүлэх үү?" });
                    await dialog.waitFor();
                    const focusTarget = await live.evaluate(() => document.activeElement.id);
                    assert.equal(focusTarget, "campus-registration-confirm");
                    await live.keyboard.press("Shift+Tab");
                    await dialog.getByRole("button", {name: "Баталгаажуулах"}).evaluate(el =>
                        { if (document.activeElement !== el) throw Error("Shift+Tab left the modal"); });
                    await live.keyboard.press("Tab");
                    await dialog.getByRole("link", {name: "Буцах"}).evaluate(el =>
                        { if (document.activeElement !== el) throw Error("Tab left the modal"); });
                    await live.keyboard.press("Escape");
                    await live.waitForURL(url => url.searchParams.get("page") === "2" && !url.searchParams.has("confirm"));
                }
                if (id === "T08" && process.env.ATLAS_VERIFY_SETTINGS === "1") {
                    const fields = await live.locator("#atlas-faculty-settings").evaluate(form =>
                        Object.fromEntries(new FormData(form)));
                    for (const key of ["csrf_token", "theme", "density", "accent", "lang", "name"])
                        assert.ok(fields[key], "Missing settings field: " + key);
                    const [request] = await Promise.all([
                        live.waitForResponse(resp => resp.request().method() === "POST" &&
                            new URL(resp.url()).pathname === "/campus/teacher/settings"),
                        live.locator('button[form="atlas-faculty-settings"][type="submit"]').click(),
                    ]);
                    assert.equal(request.status(), 303);
                    await live.waitForURL("**/campus/teacher/settings");
                    await live.getByText("Таны өөрчлөлтийг хадгаллаа.").waitFor();
                }
                if (process.env.ATLAS_VERIFY_SENTINEL_PAGES === "1" && ["I02", "I05"].includes(id)) {
                    const links = () => live.locator("main table tbody tr td:first-child a").evaluateAll(nodes =>
                        nodes.map(node => node.getAttribute("href")));
                    const first = await links();
                    assert.equal(first.length, id === "I02" ? 6 : 4, "Unexpected page size");
                    await live.locator('nav.atlas-sentinel-pager a[rel="next"]').click();
                    await live.waitForURL(url => url.searchParams.get("page") === "2");
                    assert.ok((await links()).every(link => !first.includes(link)), "Repeated first-page rows");
                    await live.locator('nav.atlas-sentinel-pager a[rel="prev"]').click();
                    await live.waitForURL(url => url.searchParams.get("page") === "1");
                    assert.deepEqual(await links(), first);
                    await live.locator('#sentinel-search').fill("unmatched-atlas-query");
                    await live.locator('button.atlas-sentinel-search-submit').click();
                    await live.waitForURL(url => url.searchParams.get("query") === "unmatched-atlas-query");
                    assert.equal(new URL(live.url()).searchParams.get("page"), null, "Filter should reset page");
                    await live.getByText("Бичлэг олдсонгүй.", { exact: true }).waitFor();
                }
                if (process.env.ATLAS_VERIFY_SENTINEL_PAGES === "1" && id === "I04") {
                    const rows = () => live.locator("main table tbody td:first-child a").evaluateAll(nodes =>
                        nodes.map(node => node.getAttribute("href")));
                    const first = await rows();
                    assert.equal(first.length, 4);
                    await live.locator('nav.atlas-sentinel-pager a[rel="next"]').click();
                    await live.waitForURL(url => url.searchParams.get("page") === "2");
                    const second = await rows();
                    assert.equal(second.length, 4);
                    assert.ok(second.every(url => !first.includes(url)));
                }
                if (process.env.ATLAS_VERIFY_SENTINEL_PAGES === "1" && id === "I02A" && fixtureRecord) {
                    const drawer = live.getByRole("dialog", { name: "Зөрчлийн дэлгэрэнгүй" });
                    await drawer.getByText("Хугацаа хэтэрсэн", { exact: true }).waitFor();
                    await drawer.getByText("Зөрчил мэдээлсэн", { exact: true }).waitFor();
                    await drawer.getByText("Шалгаж эхэлсэн", { exact: true }).waitFor();
                    await drawer.getByText("Сургалтын мэдээллийн сан", { exact: true }).waitFor();
                    const saveBox = await drawer.getByRole("button", { name: "Тэмдэглэл хадгалах" }).boundingBox();
                    const sampleBox = await ref.locator(".drawer > button").boundingBox();
                    assert.ok(Math.abs(saveBox.y - sampleBox.y) <= 1.5,
                        `Sentinel save button: ${saveBox.y} versus ${sampleBox.y}`);
                    await drawer.getByText("Дэлгэрэнгүй мэдээлэл", { exact: true }).click();
                    await drawer.getByRole("link", { name: "Odoo-д нээх" }).waitFor();
                    const [submit] = await Promise.all([
                        live.waitForResponse(resp => resp.request().method() === "POST" &&
                            new URL(resp.url()).pathname === "/atlas/sentinel/I02"),
                        drawer.getByRole("button", { name: "Тэмдэглэл хадгалах" }).click(),
                    ]);
                    assert.equal(submit.status(), 303);
                    await drawer.getByText("Шалгалтын тэмдэглэл хадгалагдлаа.", { exact: true }).waitFor();
                }
                if (process.env.ATLAS_VERIFY_BREAKPOINTS === "1" && ["W01", "S01", "T01", "I01", "O01"].includes(id)) {
                    for (const width of [360, 390, 430, 768, 1024, 1440]) {
                        await live.setViewportSize({ width, height: 900 });
                        const bounds = await live.evaluate(() => ({
                            viewport: document.documentElement.clientWidth,
                            content: document.documentElement.scrollWidth,
                            sidebar: !!document.querySelector(".sidebar")?.getBoundingClientRect().width,
                            tabbar: !!document.querySelector(".bottomnav")?.getBoundingClientRect().width,
                        }));
                        if (bounds.content > bounds.viewport + 1) {
                            const overflow = await live.evaluate(() => [...document.querySelectorAll("main *")]
                                .filter(node => node.getBoundingClientRect().right > document.documentElement.clientWidth + 1)
                                .slice(0, 8).map(node => node.tagName + "." + node.getAttribute("class")).join(", "));
                            assert.fail(`${id} has body overflow at ${width}px (${bounds.content}px): ${overflow}`);
                        }
                        if (id !== "W01") assert.equal(bounds.sidebar, width > 760, `${id} sidebar at ${width}px`);
                        if (["S01", "T01", "I01"].includes(id)) {
                            assert.equal(bounds.tabbar, width <= 760, `${id} mobile navigation at ${width}px`);
                        }
                    }
                }
                if (process.env.ATLAS_VERIFY_CATALOG_PAGES === "1" && ["O03", "O04"].includes(id)) {
                    const rows = () => live.locator("main tbody td:first-child a").evaluateAll(nodes =>
                        nodes.map(node => node.getAttribute("href")));
                    const first = await rows();
                    assert.equal(first.length, await ref.locator("main tbody tr").count());
                    await live.locator('nav.atlas-list-pager a[rel="next"]').click();
                    await live.waitForURL(url => url.searchParams.get("page") === "2");
                    const second = await rows();
                    assert.ok(second.length && second.every(row => !first.includes(row)));
                    await live.locator('nav.atlas-list-pager a[rel="prev"]').click();
                    await live.waitForURL(url => url.searchParams.get("page") === "1");
                    assert.deepEqual(await rows(), first);
                }
                if (process.env.ATLAS_VERIFY_CATALOG_PAGES === "1" && id === "S04") {
                    const more = live.locator("details.atlas-attendance-additional");
                    if (await more.count()) {
                        await more.locator("summary").click();
                        const course = more.locator(".progressrow a").first();
                        await course.click();
                        await live.waitForURL(url => url.searchParams.has("course"));
                        await live.getByRole("link", { name: "Бүх хичээл", exact: true }).waitFor();
                    }
                }
                if (process.env.ATLAS_VERIFY_CATALOG_PAGES === "1" && id === "S02M" && process.env.ATLAS_REFERENCE_DATA === "1") {
                    const agenda = live.locator("main .mobileagenda");
                    assert.equal(await agenda.locator(":scope > .lineitem").count(), 3);
                    await agenda.locator("details summary").click();
                    const later = agenda.locator('details a[href*="day="]').first();
                    assert.ok(await later.isVisible());
                    await later.click();
                    await live.waitForURL(url => url.searchParams.has("day"));
                    await live.locator("main .mobileagenda > .lineitem").first().waitFor();
                    assert.equal(await live.locator("main .mobileagenda details").count(), 0);
                    const nextWeek = live.locator(".campus-week-nav .campus-week-arrow").last();
                    assert.equal(await nextWeek.evaluate(node => getComputedStyle(node).opacity), "1");
                }
                if (process.env.ATLAS_VERIFY_CATALOG_PAGES === "1" && id === "T01" && process.env.ATLAS_REFERENCE_DATA === "1") {
                    const cards = () => live.locator("#teacher-classes .course a").evaluateAll(links =>
                        links.map(link => link.getAttribute("href")));
                    const first = await cards();
                    assert.equal(first.length, await ref.locator("main .course").count());
                    await live.locator('#teacher-classes a[rel="next"]').click();
                    await live.waitForURL(url => url.searchParams.get("page") === "2");
                    const later = await cards();
                    assert.ok(later.length && later.every(url => !first.includes(url)));
                }
                if (process.env.ATLAS_VERIFY_RISK_MATRIX === "1" && id === "I03") {
                    const target = live.locator(".heat a.heatcell").filter({hasText: /^[1-9]/}).first();
                    await target.waitFor();
                    const path = new URL(await target.getAttribute("href"), ODOO);
                    await target.click();
                    await live.waitForURL(url => url.searchParams.get("likelihood") === path.searchParams.get("likelihood") &&
                        url.searchParams.get("impact") === path.searchParams.get("impact"));
                    assert.ok(await live.locator("main table tbody tr td a").count());
                    assert.equal(await live.locator('form input[name="likelihood"]').first().getAttribute("value"),
                        path.searchParams.get("likelihood"));
                }
                let checkedGradeLayout = false;
                if (process.env.ATLAS_VERIFY_GRADE_LAYOUT === "1" && ["O02", "O02A"].includes(id)) {
                    const measure = async page => page.evaluate(() => {
                        const rect = selector => [...document.querySelectorAll(selector)].map(el => {
                            const {x, y, width, height} = el.getBoundingClientRect();
                            return [x, y, width, height];
                        });
                        return { queue: rect("main .two > section:first-child .lineitem"),
                            compare: rect("main .compare > div"), dialog: rect("main .dialog") };
                    });
                    const expected = await measure(ref);
                    const actual = await measure(live);
                    for (const [part, boxes] of Object.entries(expected)) {
                        assert.equal(actual[part].length, boxes.length, id + " " + part + " count");
                        for (const [index, box] of boxes.entries()) {
                            for (const [side, value] of box.entries()) {
                                assert.ok(Math.abs(actual[part][index][side] - value) <= 1.5,
                                    `${id} ${part} ${index} ${side}: ${actual[part][index][side]} versus ${value}`);
                            }
                        }
                    }
                    if (id === "O02") {
                        const links = () => live.locator("main .two > section:first-child .lineitem a").evaluateAll(nodes =>
                            nodes.map(node => new URL(node.href).searchParams.get("grade_id")));
                        const first = await links();
                        await live.locator('.atlas-grade-pager a[rel="next"]').click();
                        await live.waitForURL(url => url.searchParams.get("page") === "2");
                        const second = await links();
                        assert.ok(second.length && second.every(key => !first.includes(key)));
                        await live.locator("details.atlas-grade-reason summary").click();
                        await live.locator("details.atlas-grade-reason[open] p").waitFor();
                        await live.getByRole("link", {name: "Татгалзах", exact: true}).click();
                        await live.locator('#atlas-reject-title').waitFor();
                        await live.keyboard.press("Escape");
                        await live.waitForURL(url => url.searchParams.get("page") === "2" && !url.searchParams.has("confirmation"));
                    }
                    if (id === "O02A") {
                        const dialog = live.getByRole("dialog", {name: "Хүсэлтийг татгалзах"});
                        await dialog.waitFor();
                        await live.waitForFunction(() => document.activeElement.id === "atlas-reject-title");
                        await live.keyboard.press("Tab");
                        assert.ok(await dialog.locator("textarea").evaluate(node => document.activeElement === node));
                        await live.keyboard.press("Shift+Tab");
                        assert.ok(await dialog.getByRole("button", {name: "Татгалзах"}).evaluate(node => document.activeElement === node));
                    }
                    checkedGradeLayout = true;
                }
                assert.equal(errors.length, 0);
                results.push({ id, route, http: firstStatus, liveClass, referenceWidth: expected.width,
                    referenceHeight: expected.height, cssMatch, rePaintDiffer, pixelsDiffer, againstPng, liveDimensions, zipDimensionsMatch, localRenderDimensionsMatch,
                    referenceMetrics, liveMetrics, anchored, pairedFilters, pairedTables,
                    checkedFilters, checkedTables, checkedRiskPalette, checkedGradeLayout,
                    checkedAdmissionsLayout, checkedSentinelChart, errors, ok: true });
                console.log("PASS", id, "ZIP CSS", cssMatch, "live vs ZIP render", pixelsDiffer, "%");
            } catch (error) {
                results.push({ id, ok: false, reason: error.message.split("\n")[0].slice(0, 200) });
                console.error("FAIL", id, results.at(-1).reason);
            } finally {
                await refCtx.close();
                await live?.close();
            }
        }
    } finally {
        await browser.close();
        if (process.env.ATLAS_VERIFY_ENTRY_ONLY !== "1") {
            fs.writeFileSync(path.join(out, "results-" + (filters.join("-") || "all") + ".json"), JSON.stringify(results, null, 2) + "\n");
        }
    }
    if (results.some(row => !row.ok)) process.exitCode = 1;
}
main().catch(error => { console.error(error.message); process.exitCode = 1; });
