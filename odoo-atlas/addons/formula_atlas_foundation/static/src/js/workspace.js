/** @odoo-module **/

import { Component, useRef, useState } from "@odoo/owl";
import { useBus, useService } from "@web/core/utils/hooks";
import { patch } from "@web/core/utils/patch";
import { WebClient } from "@web/webclient/webclient";
import { getAppearance, setAppearance } from "./appearance";

function isSentinel(menu) {
    return /^(university_(isms|access|mfa)|formula_(command_center|incident_console|control_explorer|integration_hub|isms_copilot))/.test(menu.xmlid || "");
}

function isAcademic(menu) {
    return /^(campus_|formula_(campus|grade))/.test(menu.xmlid || "");
}

export class AtlasWorkspace extends Component {
    static template = "formula_atlas_foundation.Workspace";
    static props = {};

    setup() {
        this.allowedMenuService = useService("menu");
        this.dialog = useRef("dialog");
        this.queryField = useRef("queryField");
        this.launcher = useRef("launcher");
        this.mobileNav = useRef("mobileNav");
        this.state = useState({ menuVersion: 0, query: "", pending: false, selected: null, appearance: getAppearance() });
        useBus(this.env.bus, "MENUS:APP-CHANGED", () => this.state.menuVersion++);
    }

    get apps() {
        // Only trees that Odoo loaded for this user. Never query ir.ui.menu directly.
        void this.state.menuVersion;
        return this.allowedMenuService.getApps().map((app) => this.allowedMenuService.getMenuAsTree(app.id));
    }

    get currentApp() {
        void this.state.menuVersion;
        return this.allowedMenuService.getCurrentApp();
    }

    get role() {
        return this.currentApp && isSentinel(this.currentApp) ? "sentinel" : "operations";
    }

    get groups() {
        const apps = this.apps;
        return [
            { label: "Sentinel · Аюулгүй байдал", apps: apps.filter(isSentinel) },
            { label: "Operations · Сургалт", apps: apps.filter(isAcademic) },
            { label: "Ажлын бусад хэсэг", apps: apps.filter((app) => !isSentinel(app) && !isAcademic(app)) },
        ].filter((group) => group.apps.length);
    }

    get searchResults() {
        const query = this.state.query.trim().toLocaleLowerCase("mn");
        const matches = [];
        function visit(menu, ancestors) {
            const trail = [...ancestors, menu.name];
            if (menu.actionID && trail.join(" ").toLocaleLowerCase("mn").includes(query)) {
                matches.push({ menu, trail: ancestors.join(" / ") });
            }
            for (const child of menu.childrenTree) {
                visit(child, trail);
            }
        }
        for (const app of this.apps) {
            visit(app, []);
        }
        return matches.slice(0, 15);
    }

    openSearch() {
        this.state.query = "";
        this.dialog.el.showModal();
        this.queryField.el.focus();
    }

    onSearchKey(event) {
        if (event.key === "Escape") {
            event.preventDefault();
            event.stopPropagation();
            this.closeSearch();
        }
    }

    closeSearch() {
        if (this.dialog.el.open) {
            this.dialog.el.close();
        }
    }

    restoreFocus() {
        this.launcher.el?.focus();
    }

    changeAppearance(event) {
        this.state.appearance = event.target.value;
        setAppearance(this.state.appearance);
    }

    async select(menu) {
        if (this.state.pending || !menu.actionID) {
            return;
        }
        this.closeSearch();
        this.state.pending = true;
        const mobile = this.mobileNav.el;
        if (mobile?.open) {
            mobile.open = false;
            mobile.querySelector("summary")?.focus();
        }
        try {
            await this.allowedMenuService.selectMenu(menu);
            this.state.selected = menu.id;
        } finally {
            this.state.pending = false;
        }
    }
}

patch(WebClient, { components: { ...WebClient.components, AtlasWorkspace } });
