const { chromium } = require("playwright");
const assert = require("node:assert/strict");
const { execFileSync } = require("node:child_process");
const { mkdtempSync, readFileSync, rmSync } = require("node:fs");
const { tmpdir } = require("node:os");
const { join, resolve } = require("node:path");

const root = resolve(__dirname, "..");
const snapshotDir = mkdtempSync(join(tmpdir(), "links-smoke-"));
let data;
try {
  const snapshot = process.env.LINKS_SMOKE_DATA_PATH || join(snapshotDir, "links.json");
  if (!process.env.LINKS_SMOKE_DATA_PATH) {
    execFileSync("python3", ["scripts/sync_links.py", "--fixture", "tests/fixtures/airtable.json", snapshot], { cwd: root });
  }
  data = JSON.parse(readFileSync(snapshot, "utf8"));
} finally {
  rmSync(snapshotDir, { recursive: true, force: true });
}

const destinations = new Set([
  ...data.favorites.map((item) => item.url),
  ...data.sections.flatMap((section) => section.items.map((item) => item.primaryUrl)),
]);

(async () => {
  const browser = await chromium.launch(process.env.CHROMIUM_PATH
    ? { executablePath: process.env.CHROMIUM_PATH }
    : { channel: "chrome" });
  const url = process.env.SITE_URL || "http://localhost:8080/";
  try {
    for (const width of [320, 375, 560, 561, 768, 1280]) {
      const page = await browser.newPage({ viewport: { width, height: 900 }, reducedMotion: "reduce" });
      try {
        await page.addInitScript(() => {
          if (localStorage.getItem("wl-theme") === null) localStorage.setItem("wl-theme", "dark");
        });
        await page.goto(url);
        const links = page.locator("main a");
        const hrefs = await links.evaluateAll((anchors) => anchors.map((anchor) => anchor.getAttribute("href")));
        assert.deepEqual(new Set(hrefs), destinations);
        assert.equal(await page.locator(".favorites-section .directory-row").count(), data.favorites.length);
        assert.equal(await page.locator(".collection-stats dd").first().textContent(), String(destinations.size));

        assert.equal(await page.locator("main details").count(), 0);
        assert.equal(await page.getByText("Always within reach", { exact: true }).isVisible(), true);
        assert.equal(await page.locator("main a:visible").count(), hrefs.length);
        const row = page.locator(".directory-section .directory-row").first();
        const query = await row.locator(".row-title").textContent();

        const search = page.getByRole("searchbox", { name: "Search links and projects" });
        await page.keyboard.press("/");
        assert.equal(await search.evaluate((element) => document.activeElement === element), true);
        await search.fill(query);
        await row.waitFor({ state: "visible" });
        await search.fill("no destination should match this");
        assert.match(await page.getByRole("status").textContent(), /No matches/);
        assert.equal(await page.locator("main a:visible").count(), 0);
        await page.keyboard.press("Escape");
        assert.equal(await page.locator("main a:visible").count(), hrefs.length);
        assert.equal(await search.inputValue(), "");

        assert.equal(await page.locator("html").getAttribute("data-theme"), "color");
        for (const mode of ["Light", "Color"]) {
          const button = page.getByRole("button", { name: mode, exact: true });
          await button.click();
          assert.equal(await button.getAttribute("aria-pressed"), "true");
          assert.equal(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth), true, `Overflow at ${width}px in ${mode}`);
        }

        await search.fill(query);
        await page.reload();
        assert.equal(await page.locator("html").getAttribute("data-theme"), "color");
        assert.equal(await page.locator("main a:visible").count(), hrefs.length);
      } finally {
        await page.close();
      }
    }

    const noScript = await browser.newPage({ javaScriptEnabled: false });
    await noScript.goto(url);
    await noScript.locator(".directory-row").first().waitFor({ state: "visible" });
    assert.equal(await noScript.locator(".search").isVisible(), false);
    await noScript.close();
  } finally {
    await browser.close();
  }
  console.log("Destinations, inline search, themes, expanded sections, and page widths passed, including browsing without JavaScript.");
})().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
