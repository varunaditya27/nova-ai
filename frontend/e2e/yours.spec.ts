import { readFileSync } from "node:fs";
import { expect, test } from "@playwright/test";
import { returning, say } from "./helpers";

const API = "http://127.0.0.1:8191";

test.beforeEach(async ({ page }) => returning(page));

test("a reminder asked for in words is on the list, comes due, and is in the conversation", async ({ page, request }) => {
  await page.goto("/");
  await say(page, "remind me to call the bank in 1 minute");
  await expect(page.getByText(/I'll remind you today at .*: call the bank/).last()).toBeVisible();
  await page.goto("/errands");
  await expect(page.getByRole("region", { name: "What I’ll remind you about" }).getByText("call the bank")).toBeVisible();

  // Something already due, added the way the page adds it; the job says it; the open page shows it.
  await request.post(`${API}/tools/records/reminders`, { data: { text: "water the plants", due_at: "2020-01-01T09:00" } });
  await page.goto("/");
  await request.post(`${API}/admin/jobs/reminders`);
  await expect(page.getByText(/You asked me to remind you: water the plants/)).toBeVisible({ timeout: 15_000 });
  await expect(page.getByText("Nova wrote first").last()).toBeVisible();
});

test("notes and reminders can be kept by hand", async ({ page }) => {
  await page.goto("/errands");
  const notes = page.getByRole("region", { name: "Notes I’m keeping for you" });
  await notes.getByLabel("Write it down here").fill("lab manual is with Kiran");
  await notes.getByRole("button", { name: "Keep it" }).click();
  await expect(notes.getByText("lab manual is with Kiran")).toBeVisible();
  await notes.getByRole("button", { name: /^Finished with it/ }).click();
  await expect(notes.getByText("lab manual is with Kiran")).toHaveCount(0);
  await page.getByRole("listitem").filter({ hasText: "Marked done: lab manual is with Kiran" }).getByRole("button", { name: "Undo" }).click();
  await expect(notes.getByText("lab manual is with Kiran")).toBeVisible();
});

test("a goal knows why, what gets in the way, and what helps", async ({ page }) => {
  await page.goto("/goals");
  await page.getByRole("link", { name: /Get an internship this year/ }).click();
  await expect(page.getByText("To find out if you are any good at this")).toBeVisible();
  await expect(page.getByText("Freezes on graph questions")).toBeVisible();
  await page.getByRole("button", { name: "Set it aside" }).click();
  await page.getByRole("link", { name: "All goals" }).click();
  await page.getByRole("tab", { name: "Set aside" }).click();
  await page.getByRole("link", { name: /Get an internship this year/ }).click();
  await page.getByRole("button", { name: "Pick it back up" }).click();
  await expect(page.getByText(/In progress/).first()).toBeVisible();
});

test("a memory can be given a day to be forgotten", async ({ page }) => {
  await page.goto("/memory");
  await page.getByRole("tab", { name: /happened/i }).click();
  await page.locator("main li button").first().click();
  await page.getByRole("button", { name: "Forget this later" }).click();
  await page.getByLabel("The day I should forget it").fill("2027-06-01");
  await page.getByRole("button", { name: "Forget it then" }).click();
  await expect(page.getByText(/I’ll forget it on .*2027/).first()).toBeVisible();
});

test("the story has chapters, weeks and look-backs", async ({ page }) => {
  await page.goto("/story");
  await expect(page.getByRole("heading", { name: "The year of the offer" }).first()).toBeVisible();
  await expect(page.getByText("What I remember from it").first()).toBeVisible();
  await page.getByRole("tab", { name: "Weeks" }).click();
  await expect(page.getByText(/conversations?$/).first()).toBeVisible();
  await page.getByRole("tab", { name: "Looking back" }).click();
  await expect(page.locator("main h2").first()).toBeVisible();
});

test("what a conversation was about can be read, corrected and reopened", async ({ page }) => {
  await page.goto("/story");
  await page.getByRole("tab", { name: "Conversations" }).click();
  const first = page.locator("main li").first();
  await first.getByRole("button", { name: /^Change this note/ }).click();
  await first.getByLabel("New words for this note").fill("They got the offer and told Amma.");
  await first.getByRole("button", { name: "Keep", exact: true }).click();
  await expect(page.getByText("They got the offer and told Amma.")).toBeVisible();
  await first.getByRole("link", { name: /Read it again/ }).click();
  await expect(page).toHaveURL(/\/\?m=/);
});

test("upkeep says what happened, in words", async ({ page }) => {
  await page.goto("/upkeep");
  await page.getByRole("button", { name: "Verify nothing was altered: do it now" }).click();
  await expect(page.getByText("Everything checks out: nothing was altered.")).toBeVisible();
});

test("quiet can be asked for and ended", async ({ page }) => {
  await page.goto("/privacy");
  await page.getByRole("button", { name: "A week" }).click();
  await expect(page.getByText(/Staying quiet until/)).toBeVisible();
  await page.getByRole("button", { name: "End it now" }).click();
  await expect(page.getByText("Need some quiet?")).toBeVisible();
});

// Last: it empties the server the other tests use.
test("everything can be taken away, erased, and brought back", async ({ page }) => {
  await page.goto("/privacy");
  const [download] = await Promise.all([
    page.waitForEvent("download"),
    page.getByRole("link", { name: "Download a copy" }).click(),
  ]);
  expect(download.suggestedFilename()).toMatch(/^nova-\d{4}-\d{2}-\d{2}\.json$/);
  const copy = readFileSync(await download.path());
  expect(copy.toString()).toContain("GOT THE OFFER");

  const locked = await page.request.post(`${API}/export`, { data: { passphrase: "rain on a tin roof" } });

  await page.getByRole("button", { name: "Erase everything…" }).click();
  const erase = page.getByRole("button", { name: "Erase it all" });
  await expect(erase).toBeDisabled();
  await page.getByLabel(/Type forget everything/).fill("forget everything");
  await erase.click();
  await expect(page).toHaveURL(/\/welcome$/);
  await page.goto("/people");
  await expect(page.getByText("Nobody here yet.")).toBeVisible();

  await page.goto("/privacy");
  await page
    .getByLabel("A copy of Nova’s memory")
    .setInputFiles({ name: "nova.json", mimeType: "application/json", buffer: await locked.body() });
  await page.getByLabel(/This copy is locked/).fill("not the passphrase");
  await page.getByRole("button", { name: "Open it" }).click();
  await expect(page.getByText("That isn’t the passphrase.")).toBeVisible();
  await page.getByLabel(/This copy is locked/).fill("rain on a tin roof");
  await page.getByRole("button", { name: "Open it" }).click();
  await expect(page.getByText("Everything’s back.")).toBeVisible();
  await page.goto("/people");
  await expect(page.getByRole("link", { name: /Priya|Amma/ }).first()).toBeVisible();
});
