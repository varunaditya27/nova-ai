import { expect, type Page } from "@playwright/test";

/** Behave like a returning visitor: skip the first-run welcome redirect. */
export async function returning(page: Page) {
  await page.addInitScript(() => localStorage.setItem("nova-welcomed", "1"));
}

/** Say something and wait until Nova has finished with it. */
export async function say(page: Page, text: string) {
  const box = page.getByLabel("Say something to Nova");
  await box.fill(text);
  await box.press("Enter");
  await expect(page.locator("html[data-busy]")).toHaveCount(0, { timeout: 30_000 });
}

let said = 0;
/** The same words, but not the same as anything said before: every test shares one conversation. */
export const once = (text: string) => `${text} (${Date.now().toString(36)}${said++})`;
