const root = document.documentElement;
const prefix = document.body.dataset.storagePrefix || "links";
const themeKey = prefix + "-theme";

const themeSwitch = document.querySelector(".theme-switch");
const themeButtons = [...themeSwitch.querySelectorAll("button")];

function updateThemeButtons() {
    for (const button of themeButtons) {
        button.setAttribute("aria-pressed", String(button.dataset.setTheme === root.dataset.theme));
    }
}

updateThemeButtons();
themeSwitch.hidden = false;
for (const button of themeButtons) {
    button.addEventListener("click", () => {
        root.dataset.theme = button.dataset.setTheme;
        updateThemeButtons();
        try {
            localStorage.setItem(themeKey, root.dataset.theme);
        } catch (error) {}
    });
}

const sections = [...document.querySelectorAll("[data-section]")].map((element) => ({
    element,
    links: [...element.querySelectorAll("[data-search]")],
    title: element.querySelector("h2").textContent.trim().toLowerCase(),
}));
const input = document.querySelector("#search-input");
const status = document.querySelector(".search-status");

function filterLinks() {
    const query = input.value.trim().toLowerCase();
    const terms = query ? query.split(/\s+/) : [];
    let matches = 0;
    for (const { element, links, title } of sections) {
        let visible = false;
        for (const link of links) {
            const text = title + " " + link.dataset.search.toLowerCase();
            link.hidden = !terms.every((term) => text.includes(term));
            if (!link.hidden) {
                matches += 1;
                visible = true;
            }
        }
        element.hidden = Boolean(query) && !visible;
    }

    status.textContent = query
        ? matches === 0 ? "No matches found. Try another search." : `${matches} matching ${matches === 1 ? "link" : "links"}`
        : "";
}

input.closest("label").hidden = false;
input.addEventListener("input", filterLinks);
filterLinks();

document.addEventListener("keydown", (event) => {
    if (event.isComposing || event.ctrlKey || event.metaKey || event.altKey || event.defaultPrevented) return;
    if (event.key === "/" && !event.target.closest("input, textarea, select") && !event.target.isContentEditable) {
        event.preventDefault();
        input.focus();
    }
    if (event.key === "Escape" && document.activeElement === input) {
        event.preventDefault();
        input.value = "";
        filterLinks();
    }
});
