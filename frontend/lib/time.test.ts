import { describe, expect, it } from "vitest";
import { relativeTime, weekRange } from "@/lib/time";

describe("relativeTime", () => {
  it("returns an empty string for null or unparseable input", () => {
    expect(relativeTime(null)).toBe("");
    expect(relativeTime("not-a-date")).toBe("");
  });

  it("describes the past in human units", () => {
    const twoDaysAgo = new Date(Date.now() - 2 * 86_400_000).toISOString();
    expect(relativeTime(twoDaysAgo)).toBe("2 days ago");
  });

  it("collapses very recent times to a minute-grained phrase", () => {
    const justNow = new Date(Date.now() - 5_000).toISOString();
    // numeric:auto renders 0 minutes as "this minute"
    expect(relativeTime(justNow)).toMatch(/this minute|minute/);
  });
});

describe("a week in words", () => {
  it("names the month once, or both", () => {
    expect(weekRange("2026-12-14", "2026-12-20")).toMatch(/^December 14\s?–\s?20$/);
    expect(weekRange("2026-11-30", "2026-12-06")).toMatch(/^Nov 30\s?–\s?Dec 6$/);
  });
});
