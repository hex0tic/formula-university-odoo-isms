#!/usr/bin/env node
// Local browser QA only. No cookies, credentials or private payloads in the report.
const assert = require("node:assert/strict");
const crypto = require("node:crypto");
const fs = require("node:fs");
const path = require("node:path");
const pwFallback = path.join(process.env.HOME, ".cache/codex-runtimes/codex-primary-runtime/dependencies/node/node_modules/playwright");
const { chromium } = require(process.env.FORMULA_PLAYWRIGHT || pwFallback);
const root = path.resolve(__dirname, "../..");
const credentials = (name) => JSON.parse(fs.readFileSync(path.join(root, "evidence", "private", name + ".json")));
const origin = process.env.FORMULA_ATLAS_BASELINE === "1" ? "http://127.0.0.1:8071" : "http://127.0.0.1:8072";
const baseline = origin.endsWith(":8071");
const output = path.join(root, "evidence", "private", "atlas", baseline ? "before" : "after");
const jobs = process.argv.slice(2);
const wants = (name) => !jobs.length || jobs.includes(name);
fs.mkdirSync(output, { recursive: true });

const failures = [];
const results = [];
const collected = {};
function totp(secret) {
    const alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567";
    const bits = [...secret.toUpperCase().replace(/[^A-Z2-7]/g, "")].map((c) => alphabet.indexOf(c).toString(2).padStart(5, "0")).join("");
    const key = Buffer.from((bits.match(/.{8}/g) || []).map((chunk) => parseInt(chunk, 2)));
    const count = Buffer.alloc(8);
    count.writeBigUInt64BE(BigInt(Math.floor(Date.now() / 30000)));
    const hash = crypto.createHmac("sha1", key).update(count).digest();
    return String((hash.readUInt32BE(hash.at(-1) & 15) & 0x7fffffff) % 1000000).padStart(6, "0");
}

async function context(browser, width = 1440, colorScheme = "light") {
    const ctx = await browser.newContext({ viewport: { width, height: 900 }, colorScheme, reducedMotion: "reduce", locale: "mn-MN" });
    const page = await ctx.newPage();
    page.setDefaultTimeout(9000);
    page.on("pageerror", (error) => failures.push({ type: "pageerror", path: new URL(page.url()).pathname, error: error.message.split("\n")[0] }));
    page.on("console", async (message) => {
        if (message.type() !== "error" || !/module|stylesheet|owl|asset|template/i.test(message.text())) return;
        const causes = await Promise.all(message.args().map((arg) =>
            arg.evaluate((value) => value instanceof Error ? [value.message, value.cause?.message, value.cause?.stack?.split("\n").slice(0, 3).join(" ")] : [])
                .catch(() => [])));
        for (const cause of causes.flat().filter(Boolean)) console.error("BROWSER", cause.slice(0, 400));
        failures.push({ type: "console", path: new URL(page.url()).pathname, error: message.text().split("\n").filter((line, n) => n === 0 || /Cause[ds]?|Cannot|is not a function|SyntaxError/i.test(line)).slice(0, 5).join(" | ").slice(0, 900) });
    });
    return { ctx, page };
}

async function login(page, account, target) {
    const query = new URLSearchParams({ redirect: target });
    await page.goto(origin + "/web/login?" + query.toString(), { waitUntil: "domcontentloaded" });
    await page.locator("input[name=login]").fill(account.login);
    await page.locator("input[name=password]").fill(account.password);
    await page.locator(".oe_login_form button[type=submit]").first().click();
    if (account.secret) {
        await page.waitForURL((url) => url.pathname === "/web/login/totp");
        await page.locator("input[name=totp_token]").waitFor();
        if (!baseline) await page.getByRole("heading", { name: "Хоёр шатлалт баталгаажуулалт" }).waitFor();
        if (!baseline && account.login.endsWith("@formula.example")) {
            await page.screenshot({ path: path.join(output, "mfa-1440.png"), animations: "disabled" });
        }
        await page.locator("input[name=totp_token]").fill(totp(account.secret));
        await page.locator("form:has(input[name=totp_token]) button[type=submit]").first().click();
    }
    await page.waitForURL((url) => !url.pathname.startsWith("/web/login"));
}

async function widthCheck(page) {
    return page.evaluate(() => ({
        viewport: document.documentElement.clientWidth,
        content: document.documentElement.scrollWidth,
        body: document.body.scrollWidth,
    }));
}

async function view(page, route, name, { marker, width } = {}) {
    if (width) {
        await page.setViewportSize({ width, height: width < 600 ? 844 : 900 });
    }
    const response = await page.goto(origin + route, { waitUntil: "domcontentloaded" });
    assert.equal(response.status(), 200, name);
    if (marker) {
        await page.locator(marker).first().waitFor({ timeout: 16000 });
    }
    if (!baseline) {
        await page.locator(".fcc-skeleton,.fic-skeleton,[aria-busy='true'].fgs-layout").first().waitFor({ state: "hidden", timeout: 12000 });
    }
    await page.evaluate(() => document.fonts.ready);
    if (!baseline) {
        await page.locator("link[rel=stylesheet]").first().waitFor({ state: "attached" });
        assert.equal(await page.locator('body').getByText(/A css error occurred/i).count(), 0, "SCSS compilation failed");
    }
    const measure = await widthCheck(page);
    if (!baseline) assert.ok(measure.content <= measure.viewport + 3, `${name} overflow ${JSON.stringify(measure)}`);
    if (name) await page.screenshot({ path: path.join(output, name + ".png"), animations: "disabled" });
    if (name) collected[name] = { status: response.status(), measure };
    return response;
}

async function check(name, task) {
    try {
        await task();
        results.push({ name, ok: true });
        console.log("PASS", name);
    } catch (error) {
        const reason = error.message.split("\n").filter(Boolean).slice(0, 4).join(" ").slice(0, 480);
        results.push({ name, ok: false, reason });
        console.error("FAIL", name, reason);
    }
}

async function main() {
    const browser = await chromium.launch();
    const cl = credentials("classroom-case-credentials");
    const mfa = credentials("classroom-mfa-credentials");
    const campus = credentials("campus-demo-credentials");
    const command = "/odoo/action-formula_command_center.action_formula_command_center" + (process.env.FORMULA_ATLAS_DEBUG ? "?debug=assets" : "");
    const consoleRoute = "/odoo/action-formula_incident_console.action_formula_incident_console";
    const gradeStudio = "/odoo/action-formula_grade_studio.action_formula_grade_studio" + (process.env.FORMULA_ATLAS_DEBUG ? "?debug=assets" : "");
    const o = (needle) => baseline ? undefined : needle;
    try {
        if (wants("public")) await check("Public, catalog and admissions", async () => {
            const { page, ctx } = await context(browser);
            try {
                await view(page, "/web/login", "login-1440", { marker: o(".oe_login_form #login") });
                await view(page, "/web/login", "login-390", { width: 390, marker: o(".oe_login_form #login") });
                for (const width of [360, 390, 768, 1024, 1440]) await view(page, "/university", "university-" + width, { width, marker: "h1" });
                await view(page, "/university/programs", "programs", { marker: "h1" });
                const first = page.locator('a[href^="/university/programs/"]').first();
                if (await first.count()) await view(page, await first.getAttribute("href"), "program-detail", { marker: "h1" });
                await view(page, "/university/admissions", "admissions", { marker: "h1" });
                await view(page, "/university/admissions/apply", "apply-390", { width: 390, marker: 'form[method="post"]' });
                await view(page, "/university/admissions/status", "status-390", { marker: 'input[name="reference"]' });
            } finally { await ctx.close(); }
        });
        if (wants("student")) await check("Student portal, personal transcript and role boundaries", async () => {
            const { ctx, page } = await context(browser);
            try {
                await login(page, cl.student, "/my/campus");
                for (const width of [360, 390, 768, 1024, 1440]) await view(page, "/my/campus", "student-" + width, { width, marker: o('[data-atlas-role="campus"]') });
                for (const path of ["schedule", "grades", "attendance", "register", "requests", "notifications", "incidents"]) {
                    await view(page, "/my/campus/" + path, "student-" + path + "-390", { width: 390, marker: "h1" });
                }
                if (!baseline) {
                    await view(page, "/my/campus/settings", "student-settings", { marker: "#atlas-appearance-choice" });
                    await page.locator("#atlas-appearance-choice").selectOption("dark");
                    await view(page, "/my/campus", "student-dark-390", { marker: '[data-atlas-role="campus"]' });
                    assert.equal(await page.locator("html").getAttribute("data-atlas-theme"), "dark", "Student theme must persist across pages");
                }
                const pdf = await ctx.request.get(origin + "/my/campus/transcript.pdf");
                assert.equal((await pdf.body()).subarray(0, 4).toString(), "%PDF");
                assert.match(pdf.headers()["cache-control"], /no-store/);
                assert.ok([403, 404].includes((await ctx.request.get(origin + "/campus/teacher")).status()));
                const query = await ctx.request.post(origin + "/web/dataset/call_kw/isms.incident/search_read", {
                    data: { jsonrpc: "2.0", id: 1, method: "call", params: { model: "isms.incident", method: "search_read", args: [[]], kwargs: { fields: ["name"], limit: 1 } } },
                });
                if (query.ok()) assert.ok((await query.json()).error, "Student should not receive internal ISMS records");
            } finally { await ctx.close(); }
        });
        if (wants("teacher")) await check("Faculty portal and assigned offering", async () => {
            const { ctx, page } = await context(browser);
            try {
                await login(page, cl.teacher, "/campus/teacher");
                for (const width of [360, 390, 768, 1024, 1440]) await view(page, "/campus/teacher", "teacher-" + width, { width, marker: o('[data-atlas-role="faculty"]') });
                await view(page, "/campus/teacher/offerings/36", "roster", { marker: "h1" });
                const session = page.locator('a[href^="/campus/teacher/sessions/"]').first();
                const grade = page.locator('a[href^="/campus/teacher/grades/"]').first();
                const urls = await Promise.all([session.getAttribute("href").catch(() => null), grade.getAttribute("href").catch(() => null)]);
                if (urls[0]) await view(page, urls[0], "attendance-390", { width: 390, marker: 'form[method="post"]' });
                if (urls[1]) await view(page, urls[1], "grade-request", { width: 1440, marker: 'form[method="post"]' });
                await view(page, "/campus/teacher/notifications", "faculty-notifications", { marker: "h1" });
                await view(page, "/my/campus/incidents", "faculty-report", { marker: "h1" });
                if (!baseline) await view(page, "/campus/teacher/settings", "faculty-settings", { marker: "#atlas-appearance-choice" });
                assert.equal((await ctx.request.get(origin + "/campus/teacher/offerings/99999999")).status(), 404);
                assert.equal((await ctx.request.post(origin + "/campus/teacher/sessions/1", { form: {} })).status(), 400, "Web attendance form still requires CSRF");
            } finally { await ctx.close(); }
        });
        if (wants("internal")) {
            await check("Sentinel: dashboard, incident console, theme and menu keyboard", async () => {
                const { ctx, page } = await context(browser);
                try {
                    await login(page, mfa.ciso, command);
                    await view(page, command, "sentinel-1440", { marker: ".fcc-h1" });
                    await view(page, command, "sentinel-390", { width: 390, marker: ".fcc-h1" });
                    await view(page, consoleRoute, "incident-console", { width: 1440, marker: ".fic-h1" });
                    const issue = page.locator(".fic-item button").first();
                    if (!baseline) {
                        await issue.click();
                        await page.locator("dialog.fic-drawer[open] .fic-drawer-title").waitFor();
                        await page.screenshot({ path: path.join(output, "incident-drawer.png"), animations: "disabled" });
                        await page.keyboard.press("Escape");
                        await page.locator("dialog.fic-drawer[open]").waitFor({ state: "hidden" });
                    }
                    if (!baseline) {
                        await page.locator(".atlas-search-trigger").click();
                        const field = page.getByLabel("Зөвшөөрөгдсөн цэсийн нэр");
                        await field.fill("эрсдэл");
                        await page.locator(".atlas-search-results button").filter({ hasText: /эрсдэл/i }).first().waitFor();
                        await page.keyboard.press("Escape");
                        await page.locator("dialog.atlas-quick-search[open]").waitFor({ state: "hidden" });
                        await page.waitForFunction(() => document.activeElement?.classList.contains("atlas-search-trigger"));
                        await page.locator(".atlas-appearance select").selectOption("dark");
                        await page.waitForFunction(() => document.documentElement.dataset.atlasTheme === "dark");
                        await view(page, command, "sentinel-dark", { marker: ".fcc-h1" });
                        await view(page, "/odoo/action-formula_control_explorer.action_formula_control_explorer", "controls", { marker: ".fce-stat-value" });
                        assert.equal(await page.locator("html").getAttribute("data-atlas-theme"), "dark");
                    }
                } finally { await ctx.close(); }
            });
            await check("Operations: MFA registrar uses grade studio", async () => {
                const { ctx, page } = await context(browser);
                try {
                    await login(page, mfa.reviewer, gradeStudio);
                    await view(page, gradeStudio, "operations-studio", { marker: ".fgs-h1" });
                    if (!baseline) {
                        await page.locator(".fgs-row").first().click();
                        await page.locator(".fgs-score-section").waitFor();
                        await page.screenshot({ path: path.join(output, "operations-grade-detail.png"), animations: "disabled" });
                    }
                    if (!baseline) {
                        await page.locator(".atlas-search-trigger").click();
                        await page.getByLabel("Зөвшөөрөгдсөн цэсийн нэр").fill("Аудит лог");
                        await page.locator(".atlas-no-results").waitFor();
                        assert.equal(await page.locator(".atlas-search-results button").count(), 0, "Menu search must only contain authorized entries");
                    }
                } finally { await ctx.close(); }
            });
        }
        if (!baseline && wants("isolation")) await check("Classroom and primary retain independent builds", async () => {
            const { ctx } = await context(browser);
            try {
                for (const port of [8069, 8071]) {
                    const res = await ctx.request.get("http://127.0.0.1:" + port + "/web/login");
                    assert.equal(res.status(), 200);
                    assert.ok(!(await res.text()).includes("atlas-login-intro"));
                }
            } finally { await ctx.close(); }
        });
    } finally {
        await browser.close();
        const record = { generatedAt: new Date().toISOString(), origin, results, failures, screenshots: collected };
        fs.writeFileSync(path.join(output, "browser-" + (jobs.join("-") || "all") + ".json"), JSON.stringify(record, null, 2) + "\n");
    }
    if (results.some(({ ok }) => !ok) || failures.length) process.exitCode = 1;
}
main().catch((error) => { console.error(error.message.split("\n")[0]); process.exitCode = 1; });
