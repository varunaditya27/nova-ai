import { describe, expect, it } from "vitest";
import { buildDays, dayRange, mondayOffset, monthRange, quiltTone } from "@/lib/calendar";

describe("buildDays", () => {
  it("has every day of the month, with what was said on it", () => {
    const days = buildDays(2026, 6, { "2026-07-07": 9 });
    expect(days).toHaveLength(31);
    expect(days[6]).toEqual({ date: "2026-07-07", count: 9, dow: 2 });
    expect(days[7].count).toBe(0);
  });
});

describe("where you are, not in Greenwich", () => {
  it("opens a day at your own midnight", () => {
    const { start, end } = dayRange("2026-12-26");
    expect(new Date(start).getHours()).toBe(0);
    expect(new Date(start).getDate()).toBe(26);
    expect(new Date(end).getDate()).toBe(26);
    expect(new Date(end).getHours()).toBe(23);
  });
  it("spans the whole month", () => {
    const { start, end } = monthRange(2026, 1);
    expect([new Date(start).getMonth(), new Date(start).getDate()]).toEqual([1, 1]);
    expect([new Date(end).getMonth(), new Date(end).getDate()]).toEqual([1, 28]);
  });
  it("starts the week on Monday", () => {
    expect(mondayOffset(1)).toBe(0); // Monday
    expect(mondayOffset(0)).toBe(6); // Sunday is the last column
  });
});

describe("quiltTone", () => {
  it("leaves empty days flat and deepens busy ones, flipping the text when needed", () => {
    expect(quiltTone(0, 10).background).toBe("var(--sunk)");
    expect(quiltTone(1, 10).color).toBe("var(--ink)");
    expect(quiltTone(10, 10).color).toBe("var(--accent-ink)");
    expect(quiltTone(10, 10).background).toContain("100%");
  });
});
