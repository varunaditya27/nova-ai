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
