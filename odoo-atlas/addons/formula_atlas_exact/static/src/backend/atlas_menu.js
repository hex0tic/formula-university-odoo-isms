import { browser } from "@web/core/browser/browser";
import { patch } from "@web/core/utils/patch";
import { menuService } from "@web/webclient/menus/menu_service";
import { NavBar } from "@web/webclient/navbar/navbar";

patch(menuService, {
    async start(env) {
        const service = await super.start(env);
        const selectMenu = service.selectMenu.bind(service);
        service.selectMenu = (menu) => {
            const item = typeof menu === "number" ? service.getMenu(menu) : menu;
            if (item?.atlasRoute) {
                browser.location.assign(item.atlasRoute);
                return Promise.resolve();
            }
            return selectMenu(menu);
        };
        return service;
    },
});

patch(NavBar.prototype, {
    getMenuItemHref(item) {
        return item.atlasRoute || super.getMenuItemHref(item);
    },
});
