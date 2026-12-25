import { describe, expect, it } from "vitest";
import { TypingTracker } from "./typingSignals";

describe("TypingTracker", () => {
  it("remembers when they began and how long the draft got before they cut it", () => {
    const t = new TypingTracker();
    t.change("h", 1_000);
    t.change("hello there, I really need to tell you something", 5_000);
    t.change("hi", 7_000);
    expect(t.snapshot("hi")).toEqual({
      user_typing_started_at: new Date(1_000).toISOString(),
      peak_draft_length_chars: 48,
    });
  });

  it("starts afresh with each message", () => {
    const t = new TypingTracker();
    t.change("a long first message", 0);
    t.snapshot("a long first message");
    expect(t.snapshot("ok")).toEqual({
      user_typing_started_at: null,
      peak_draft_length_chars: 2,
    });
  });
});
