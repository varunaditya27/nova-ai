/**
 * How a message was written, not just what it says: when they began, and how long the draft got before they cut it
 * down. The server only ever sees the final text, so the page notices these. The deleted words are never sent, only
 * how many characters there were.
 */
export type TypingSignals = {
  user_typing_started_at: string | null;
  peak_draft_length_chars: number;
};

export class TypingTracker {
  private startedAt: number | null = null;
  private peak = 0;

  /** Call on every draft change with the new full text. */
  change(next: string, now: number = Date.now()): void {
    if (this.startedAt === null && next.length > 0) this.startedAt = now;
    this.peak = Math.max(this.peak, next.length);
  }

  /** Call when sending: returns this message's signals and starts afresh. */
  snapshot(finalText: string): TypingSignals {
    const signals: TypingSignals = {
      user_typing_started_at:
        this.startedAt === null ? null : new Date(this.startedAt).toISOString(),
      peak_draft_length_chars: Math.max(this.peak, finalText.length),
    };
    this.startedAt = null;
    this.peak = 0;
    return signals;
  }
}
