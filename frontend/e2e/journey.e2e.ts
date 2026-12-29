import { expect, type Page, test } from "@playwright/test";

/** Values are synthetic (backend/tests/e2e_server.py), so only their presence is checked. */

let problems: string[];

test.beforeEach(({ page }) => {
  problems = [];
  page.on("pageerror", (e) => problems.push(e.message));
  page.on("console", (m) => {
    if (m.type() === "error") problems.push(m.text());
  });
});

test.afterEach(() => {
  expect(problems, "errors in the browser console").toEqual([]);
});

// Next.js keeps the page before this one in the document, hidden.
const chart = (page: Page) => page.locator("figure svg.marks").filter({ visible: true });

test("from a question about inflation to an exported brief", async ({ page }) => {
  await test.step("1. discover the CPI indicator", async () => {
    await page.goto("/");
    await page.getByRole("searchbox", { name: "Search indicators" }).fill("inflation");
    await page.getByRole("button", { name: "Search" }).click();
    await page.getByRole("link", { name: "Consumer Price Index (CPI), all groups" }).click();
    await expect(page.getByRole("heading", { level: 1 })).toHaveText(/^Consumer Price Index/);
  });

  await test.step("2. read its source and methodology", async () => {
    await expect(page.getByRole("region", { name: "Latest value" })).toContainText(/Source/);
    await expect(page.getByText(/The Consumer Price Index \(CPI\) is/)).toBeVisible();
  });

  await test.step("3. explore its history", async () => {
    await expect(chart(page)).toBeVisible();
    await page.getByRole("button", { name: "All", exact: true }).click();
    await expect(page).toHaveURL(/range=max/);
    await expect(page.getByRole("heading", { name: /^Data \(43 periods\)/ })).toBeVisible();
    const download = page.waitForEvent("download");
    await page.getByRole("link", { name: "Download CSV", exact: true }).click();
    expect((await download).suggestedFilename()).toMatch(/\.csv$/);
  });

  await test.step("4 to 6. compare it with the cash rate, with context", async () => {
    await page
      .getByRole("region", { name: "Compare with other indicators" })
      .getByRole("link", { name: /cash rate/i })
      .click();
    await expect(page).toHaveURL(/\/comparisons\/cpi-vs-cash-rate/);
    await expect(page.getByRole("region", { name: "Why these are compared" })).toBeVisible();
    await expect(chart(page)).toBeVisible();
  });

  await test.step("7 and 8. create a brief and write an interpretation", async () => {
    await page.getByRole("button", { name: "Create brief" }).click();
    await expect(page).toHaveURL(/\/briefs\/\w+$/);
    await expect(
      page.getByRole("heading", { level: 2, name: /^Series in this brief \(2\)/ }),
    ).toBeVisible();
    await expect(chart(page)).toBeVisible();
    await page.getByRole("textbox", { name: /What it may suggest/ }).fill("My interpretation.");
    await page.getByRole("button", { name: "Save", exact: true }).click();
    await expect(page.getByRole("status")).toHaveText("All changes saved");
  });

  await test.step("move the chart beside the interpretation", async () => {
    await page.getByRole("combobox", { name: /^Move to section: Chart/ }).selectOption("suggests");
    const suggests = page.getByRole("region", { name: /What it may suggest/ });
    await expect(suggests.locator("svg.marks")).toBeVisible();
  });

  await test.step("find it again, as it was left", async () => {
    await page.getByRole("link", { name: "Briefs", exact: true }).first().click();
    await page
      .getByRole("main")
      .getByRole("link", { name: /Cash rate target/ })
      .click();
    const suggests = page.getByRole("region", { name: /What it may suggest/ });
    await expect(suggests.getByRole("textbox")).toHaveValue("My interpretation.");
    await expect(suggests.locator("svg.marks")).toBeVisible();
  });

  await test.step("export it as Markdown and PDF", async () => {
    const download = page.waitForEvent("download");
    await page.getByRole("link", { name: "Download Markdown" }).click();
    expect((await download).suggestedFilename()).toMatch(/^econbrief_.*\.zip$/);

    await page.emulateMedia({ media: "print" });
    await expect(page.getByRole("button")).toHaveCount(0);
    await expect(page.getByRole("heading", { level: 1 })).toBeVisible();
    await expect(page.getByText("My interpretation.").filter({ visible: true })).toBeVisible();
    await expect(chart(page)).toBeVisible();
    await expect(page.getByRole("heading", { name: /Sources and references/ })).toBeVisible();
  });
});

test("a move keeps focus in the brief on screen, not one opened before it", async ({ page }) => {
  await page.goto("/indicators/cpi-headline");
  for (let i = 0; i < 2; i++) {
    await page.getByRole("button", { name: "Create brief" }).click();
    await expect(page).toHaveURL(/\/briefs\/\w+$/);
    await expect(chart(page)).toBeVisible();
    if (i === 0) {
      await page.goBack();
      await expect(page).toHaveURL(/\/indicators\//);
    }
  }
  const up = page.getByRole("button", { name: /^Move up: Chart/ });
  await up.click();
  await expect(page.getByRole("button", { name: "Reset layout" })).toBeVisible();
  await expect(up).toBeFocused();
});

for (const [theme, name] of [
  ["inflation", "Inflation and prices"],
  ["labour", "Employment and the labour market"],
  ["growth", "Economic growth"],
  ["rates", "Interest rates and monetary policy"],
] as const) {
  test(`a brief can be made for the theme: ${name}`, async ({ page }) => {
    await page.goto(`/themes/${theme}`);
    await expect(page.getByRole("heading", { level: 1 })).toHaveText(name);
    await page.locator('main a[href^="/indicators/"]').first().click();
    await page.getByRole("button", { name: "Create brief" }).click();
    await expect(page).toHaveURL(/\/briefs\/\w+$/);
    await expect(chart(page)).toBeVisible();
    await expect(page.getByRole("link", { name: "Download Markdown" })).toBeVisible();
  });
}
