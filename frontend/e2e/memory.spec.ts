import { expect, test } from "@playwright/test";
import { returning } from "./helpers";

test.beforeEach(async ({ page }) => returning(page));

test("what Nova knows can be put right", async ({ page }) => {
  await page.goto("/memory");
  const facts = page.getByRole("region", { name: "What I know about you" });
  await expect(facts.getByText("Studies information science in Bengaluru, third year")).toBeVisible();

  await facts.getByRole("button", { name: /^Change this fact: Studies/ }).click();
  await facts.getByLabel("New words for this fact").fill("Studies information science in Bengaluru, final year");
  await facts.getByRole("button", { name: "Keep" }).click();
  await expect(facts.getByText("final year")).toBeVisible();

  await facts.getByLabel("Something you want me to know").fill("Never drinks coffee");
  await facts.getByRole("button", { name: "Tell me" }).click();
  await expect(facts.getByText("Never drinks coffee")).toBeVisible();
  await facts.getByRole("button", { name: "Forget this fact: Never drinks coffee" }).click();
  await facts.getByRole("button", { name: "Really forget this fact: Never drinks coffee" }).click();
  await expect(facts.getByText("Never drinks coffee")).toHaveCount(0);

  const now = page.getByRole("region", { name: "What’s going on in your life" });
  await now.getByRole("button", { name: "This is over: Interviewing at Razorpay" }).click();
  await expect(now.getByText("Interviewing at Razorpay")).toHaveCount(0);
});

test("a memory can be reworded, kept, and forgotten with a receipt that checks out", async ({ page, context }) => {
  await context.grantPermissions(["clipboard-read", "clipboard-write"]);
  await page.goto("/memory");
  await page.getByRole("tab", { name: /Things that happened/ }).click();
  await page.getByRole("button", { name: /Priya is moving to Pune/ }).click();
  const sheet = page.getByRole("dialog", { name: "A memory" });
  await sheet.getByRole("button", { name: "That’s not quite right" }).click();
  await sheet.getByLabel("How it really was").fill("Priya is moving to Mysuru, and it made her sad");
  await sheet.getByRole("button", { name: "Keep these words" }).click();
  await expect(sheet.getByText("moving to Mysuru")).toBeVisible();
  await sheet.getByRole("button", { name: "Keep this for good" }).click();
  await expect(sheet.getByText("I’m keeping this one for good.")).toBeVisible();

  await sheet.getByRole("button", { name: "Forget this" }).click();
  await expect(sheet.getByLabel(/Also erase the messages/)).toBeChecked();
  await sheet.getByRole("button", { name: "Yes, forget it" }).click();
  const gone = page.getByRole("dialog", { name: "Forgotten" });
  await gone.getByRole("button", { name: "Copy full receipt" }).click();
  const receipt = await page.evaluate(() => navigator.clipboard.readText());

  await page.goto("/privacy");
  await page.getByLabel("Check a receipt").fill(receipt);
  await page.getByRole("button", { name: "Check", exact: true }).click();
  await expect(page.getByText(/^Genuine\. Something was forgotten/)).toBeVisible();

  await page.goto("/");
  await expect(page.getByText("Something you asked me to forget.").first()).toBeAttached();
  await expect(page.getByText("moving to Pune and it's weirdly sad")).toHaveCount(0);
});

test("a person can be corrected", async ({ page }) => {
  await page.goto("/people");
  await page.getByRole("link", { name: /Rohan/ }).click();
  await page.getByRole("button", { name: "That’s not quite right" }).click();
  await page.getByLabel("Who they are to you").fill("project partner");
  await page.getByRole("button", { name: "Keep", exact: true }).click();
  await expect(page.getByText(/^Your project partner\./)).toBeVisible();
});
