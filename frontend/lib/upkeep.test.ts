import { describe, expect, it } from "vitest";
import { CHORES, howOften, outcome } from "./upkeep";

const chore = (name: string) => CHORES.find((c) => c.name === name)!;

describe("upkeep copy", () => {
  it("never shows a code, whatever a job reports", () => {
    for (const c of CHORES)
      for (const result of [{}, { error: true }, { reason: "some_new_gate", tier: "concerning", status: "X" }])
        expect(outcome(c, result)).not.toMatch(/_|undefined|NaN|true|false/);
  });
  it("says what happened", () => {
    expect(outcome(chore("memory_consolidation"), { faded: 2, patterns: 1 })).toBe(
      "2 small memories have faded, 1 thing I now simply know.",
    );
    expect(outcome(chore("memory_consolidation"), {})).toBe("Everything was already in order.");
    expect(outcome(chore("proactive_check"), { sent: 0, reason: "late_night_block" })).toContain("not at this hour");
    expect(outcome(chore("proactive_check"), { sent: 1, reason: "sent" })).toContain("I wrote to you");
    expect(outcome(chore("unread_messages"), { read: 1 })).toBe("Went back to 1 message.");
    expect(outcome(chore("integrity_check"), { status: "TAMPER_DETECTED" })).toContain("doesn’t add up");
  });
  it("says how often", () => {
    expect([1, 15, 60, 360, 1440, 10080].map(howOften)).toEqual([
      "every minute", "every 15 minutes", "every hour", "every 6 hours", "once a day", "once a week",
    ]);
  });
});
