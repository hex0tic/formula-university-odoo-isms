/** @odoo-module **/

const media = window.matchMedia("(prefers-color-scheme: dark)");
const options = new Set(["light", "dark", "system"]);

function readCookie(name) {
    return document.cookie.split("; ").find((text) => text.startsWith(name + "="))?.slice(name.length + 1);
}

function store(name, value) {
    document.cookie = `${name}=${value}; Max-Age=31536000; Path=/; SameSite=Lax${location.protocol === "https:" ? "; Secure" : ""}`;
}

function applyAppearance(mode) {
    document.documentElement.dataset.atlasTheme = mode;
    const scheme = mode === "system" ? (media.matches ? "dark" : "light") : mode;
    if (readCookie("color_scheme") !== scheme) {
        store("color_scheme", scheme);
        // Odoo selects its backend base bundle on request. Portal palettes are CSS-only.
        if (document.body?.classList.contains("o_web_client") && readCookie("color_scheme") === scheme) {
            window.location.reload();
        }
    }
}

export function getAppearance() {
    const mode = readCookie("atlas_appearance");
    if (options.has(mode)) {
        return mode;
    }
    return options.has(readCookie("color_scheme")) ? readCookie("color_scheme") : "system";
}

export function setAppearance(mode) {
    if (options.has(mode)) {
        store("atlas_appearance", mode);
        applyAppearance(mode);
    }
}

applyAppearance(getAppearance());
media.addEventListener("change", () => {
    if (getAppearance() === "system") {
        applyAppearance("system");
    }
});
document.addEventListener("change", (event) => {
    if (event.target.matches?.("[data-atlas-appearance]")) {
        setAppearance(event.target.value);
    }
});
function initControls() {
    document.body?.classList.add("formula-atlas");
    for (const select of document.querySelectorAll("select[data-atlas-appearance]")) {
        select.value = getAppearance();
    }
}
if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", initControls, { once: true });
} else {
    initControls();
}
