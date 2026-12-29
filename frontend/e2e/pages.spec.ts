import { test, expect } from "@playwright/test";
import { returning } from "./helpers";

const ROUTES = ["/", "/today", "/story", "/keepsakes", "/memory", "/people", "/goals", "/errands", "/us", "/care", "/privacy", "/upkeep"];

for (const route of ROUTES) {
  test(`${route} loads without errors and says what it is`, async ({ page }) => {
    await returning(page);
    const problems: string[] = [];
    page.on("pageerror", (e) => problems.push(e.message));
    await page.goto(route);
    await expect(page.locator("h1").first()).toBeVisible();
    await page.waitForTimeout(800);
    expect(problems).toEqual([]);
  });
}

test("no page is wider than a phone", async ({ page }) => {
  await returning(page);
  await page.setViewportSize({ width: 360, height: 740 });
  const wide: string[] = [];
  for (const route of ROUTES) {
    await page.goto(route);
    await expect(page.locator("h1").first()).toBeVisible();
    await page.waitForTimeout(900);
    const over = await page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth);
    if (over > 0) wide.push(`${route}: ${over}px`);
  }
  expect(wide).toEqual([]);
});

test("a day in our story begins at your own midnight", async ({ page }) => {
  await page.goto("/story");
  await page.getByRole("tab", { name: "Days" }).click();
  const asked = page.waitForRequest((r) => r.url().includes("/messages/search"));
  const day = page.getByRole("gridcell", { name: /[1-9]\d* messages?$/ }).last();
  const said = Number((await day.getAttribute("aria-label"))!.match(/(\d+) messages?$/)![1]);
  await day.click();
  const from = new URL((await asked).url()).searchParams.get("start")!;
  expect(from).toContain("T18:30:00"); // midnight in India
  await expect(page.getByRole("dialog").locator("ol > li")).toHaveCount(said);
});
