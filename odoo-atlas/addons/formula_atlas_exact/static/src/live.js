(() => {
    "use strict";
    for (const form of document.querySelectorAll('form.filters[method="get"]')) {
        for (const select of form.querySelectorAll("select")) {
            select.addEventListener("change", () => form.requestSubmit());
        }
    }
    for (const select of document.querySelectorAll('select[form="atlas-sentinel-filters"]')) {
        select.addEventListener("change", () => select.form?.requestSubmit());
    }
    const formDialog = document.querySelector('[aria-labelledby="campus-registration-confirm"], [aria-labelledby="atlas-reject-title"]');
    if (formDialog) {
        const heading = document.getElementById(formDialog.getAttribute("aria-labelledby"));
        const cancel = formDialog.querySelector("[data-atlas-dialog-cancel]");
        heading?.focus();
        formDialog.addEventListener("keydown", event => {
            if (event.key === "Escape") {
                event.preventDefault();
                cancel?.click();
            }
            if (event.key !== "Tab") return;
            const controls = [...formDialog.querySelectorAll("a[href], button:not([disabled]), textarea:not([disabled])")];
            const first = controls.at(0), last = controls.at(-1);
            if (document.activeElement === heading ||
                (!event.shiftKey && document.activeElement === last) ||
                (event.shiftKey && document.activeElement === first)) {
                event.preventDefault();
                (event.shiftKey ? last : first)?.focus();
            }
        });
    }
    const launch = document.querySelector(".topsearch");
    if (launch) {
        const destinations = new Map(
            [...document.querySelectorAll(".sidebar nav a[href], .bottomnav a[href]")]
                .map((element) => [element.getAttribute("href"), element.innerText.trim()])
        );
        const dialog = document.createElement("dialog");
        dialog.className = "atlas-search-dialog";
        dialog.innerHTML = '<div class="rowbetween"><strong id="atlas-search-heading">Ажлын цэс хайх</strong><button type="button" class="btn" aria-label="Хаах">×</button></div><label for="atlas-find">Цэсийн нэр</label><input type="search" id="atlas-find"><div role="status"></div>';
        dialog.setAttribute("aria-labelledby", "atlas-search-heading");
        document.body.append(dialog);
        const field = dialog.querySelector("input");
        const results = dialog.querySelector("[role=status]");
        function filter() {
            const query = field.value.trim().toLocaleLowerCase("mn");
            results.replaceChildren();
            for (const [url, title] of destinations) {
                if (!title.toLocaleLowerCase("mn").includes(query)) continue;
                const a = document.createElement("a");
                a.textContent = title;
                a.href = url;
                results.append(a);
            }
            if (!results.childElementCount) results.textContent = "Тохирох цэс олдсонгүй.";
        }
        function open() {
            if (!dialog.open) {
                field.value = "";
                filter();
                dialog.showModal();
                field.focus();
            }
        }
        launch.tabIndex = 0;
        launch.setAttribute("role", "button");
        launch.setAttribute("aria-haspopup", "dialog");
        launch.addEventListener("click", open);
        launch.addEventListener("keydown", (event) => {
            if (["Enter", " "].includes(event.key)) { event.preventDefault(); open(); }
        });
        dialog.querySelector("button").addEventListener("click", () => dialog.close());
        dialog.addEventListener("close", () => launch.focus());
        field.addEventListener("input", filter);
        document.addEventListener("keydown", (event) => {
            if (event.key.toLowerCase() === "k" && (event.metaKey || event.ctrlKey)) {
                event.preventDefault();
                open();
            }
        });
    }
    for (const control of document.querySelectorAll("[data-atlas-appearance]")) {
        control.addEventListener("click", () => {
            const mode = control.getAttribute("data-atlas-appearance");
            if (!["light", "dark", "system"].includes(mode)) return;
            document.cookie = "atlas_appearance=" + mode + "; Max-Age=31536000; Path=/; SameSite=Lax" + (location.protocol === "https:" ? "; Secure" : "");
            const target = new URL(location.href);
            target.searchParams.delete("appearance");
            location.assign(target);
        });
    }
})();
