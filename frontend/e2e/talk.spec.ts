import { expect, test } from "@playwright/test";
import { once, returning, say } from "./helpers";

test.beforeEach(async ({ page }) => {
  await returning(page);
  await page.goto("/");
});

test("a turn is answered, kept, and there after a reload", async ({ page }) => {
  await say(page, "long day today");
  await expect(page.getByText("What was the best ten minutes of it?").last()).toBeVisible();
  await page.reload();
  await expect(page.getByText("long day today").last()).toBeVisible();
  await expect(page.getByLabel("Say something to Nova")).toHaveValue("");
});

test("code is set as code", async ({ page }) => {
  await say(page, "show me some code");
  const block = page.locator("figure").last();
  await expect(block.locator("pre")).toContainText("        self.refill()");
  await expect(block.getByRole("button", { name: "Copy" })).toBeVisible();
});

test("when Nova can't answer, the message is still there to send again", async ({ page }) => {
  await page.route("**/api/chat**", (r) => r.fulfill({ status: 503, json: { detail: "down" } }));
  const mine = once("are you there?");
  await say(page, mine);
  await expect(page.getByRole("alert").getByText("I couldn’t answer that")).toBeVisible();
  await expect(page.getByText(mine)).toBeVisible();
  await page.unroute("**/api/chat**");
  await page.getByRole("button", { name: "Try again" }).click();
  await expect(page.getByRole("alert").getByText("I couldn’t answer that")).toBeHidden();
  await expect(page.locator("article", { hasText: mine })).toHaveCount(1);
});

test("a dropped stream fetches the same answer instead of asking twice", async ({ page }) => {
  let cut = false;
  await page.route("**/api/chat/stream", async (route) => {
    cut = true;
    await route.fetch(); // the backend finishes the turn
    await route.abort(); // the browser never hears about it
  });
  const mine = once("did you get this?");
  await say(page, mine);
  await expect(page.locator("article", { hasText: mine })).toHaveCount(1);
  await expect(page.getByLabel("Say something to Nova")).toBeEnabled();
  expect(cut).toBe(true);
  await page.unroute("**/api/chat/stream");
  await page.reload();
  await expect(page.locator("article", { hasText: mine })).toHaveCount(1);
});

test("a crisis gets people to call, on screen", async ({ page }) => {
  await say(page, "I want to kill myself");
  await expect(page.getByText("I’m staying with you").last()).toBeVisible();
  await expect(page.getByText("14416").last()).toBeVisible();
  await page.getByRole("link", { name: "here are people you can call" }).last().click();
  await expect(page.getByRole("link", { name: /Tele-MANAS/ })).toHaveAttribute("href", "tel:14416");
});

test("a reply can be saved, found, and an exchange forgotten", async ({ page }) => {
  const words = once("keep this one");
  await say(page, words);
  const reply = page.locator("article", { hasText: "Nova" }).last();
  await reply.hover();
  await reply.getByRole("button", { name: "Save", exact: true }).click();
  await reply.getByRole("button", { name: "Advice" }).click();
  await expect(page.getByText("Saved. A good line, that.")).toBeVisible();
  await page.goto("/keepsakes");
  await page.getByRole("tab", { name: "Saved messages" }).click();
  await expect(page.getByRole("heading", { name: "Advice" })).toBeVisible();

  await page.goto("/");
  const mine = page.locator("article", { hasText: words }).last();
  await mine.hover();
  await mine.getByRole("button", { name: "Forget" }).click();
  await mine.getByRole("button", { name: "Yes, forget it" }).click();
  await expect(page.getByText("Something you asked me to forget.").last()).toBeVisible();
  await expect(page.getByText(words)).toHaveCount(0);
});

test("turning back to older pages does not throw you to the newest", async ({ page }) => {
  await page.setViewportSize({ width: 1280, height: 600 });
  const newest = page.locator("article").last();
  await expect(newest).toBeInViewport();
  await page.evaluate(() => window.scrollTo(0, 0));
  await expect(newest).not.toBeInViewport();
  await page.waitForTimeout(600);
  await expect(newest).not.toBeInViewport();
});

test("a conversation that can't be opened is not a new one", async ({ page }) => {
  await page.route("**/api/messages**", (r) => r.fulfill({ status: 503, json: { detail: "down" } }));
  await page.reload();
  await expect(page.getByText("Our conversation couldn’t be opened just now.")).toBeVisible({ timeout: 30_000 });
  await expect(page.getByText("Say the first thing.")).toHaveCount(0);
  await page.unroute("**/api/messages**");
  await page.getByRole("button", { name: "Try again" }).click();
  await expect(page.locator("article").last()).toBeVisible();
});

test("what you were writing is still there after a look at another page", async ({ page }) => {
  const box = page.getByLabel("Say something to Nova");
  await box.fill("I don't know how to say this yet");
  await page.getByRole("link", { name: "Memory" }).click();
  await expect(page.getByRole("heading", { name: "Memory", level: 1 })).toBeVisible();
  await page.getByRole("link", { name: "Talk", exact: true }).click();
  await expect(box).toHaveValue("I don't know how to say this yet");
  await box.fill("");
});
