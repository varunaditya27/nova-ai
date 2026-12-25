import { describe, expect, it } from "vitest";
import { describeCheckIn, worthShowing } from "./care";

describe("care copy", () => {
  it("describes each level of concern in human words and hides the rest", () => {
    expect(describeCheckIn({ tier: "tier_1", kind: "self" })).toContain("very heavy");
    expect(describeCheckIn({ tier: "tier_3", kind: "self" })).toContain("heavier");
    expect(describeCheckIn({ tier: "none", kind: "self" })).toBe("");
    expect(describeCheckIn({ tier: "tier_2", kind: "hurt_by_others" })).toContain("someone was hurting you");
    const events = [
      { tier: "tier_2", kind: "self", detected_at: null },
      { tier: "none", kind: "self", detected_at: null },
    ];
    expect(worthShowing(events)).toHaveLength(1);
  });
});
