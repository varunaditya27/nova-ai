"use client";

import { useState } from "react";
import { Button } from "@/components/ui/Button";

/** The second of two deliberate steps: says exactly what goes, and lets you decide about the messages. */
export function ForgetConfirm({
  what,
  askAboutMessages = false,
  busy,
  onForget,
  onKeep,
}: {
  /** "this memory", "Priya": fills "Forget ___ for good?" */
  what: string;
  askAboutMessages?: boolean;
  busy: boolean;
  onForget: (andMessages: boolean) => void;
  onKeep: () => void;
}) {
  const [andMessages, setAndMessages] = useState(true);
  return (
    <div
      role="alertdialog"
      aria-label="Confirm forgetting"
      className="tone-sunk flex flex-col gap-4 px-6 py-6"
    >
      <h3 className="text-[length:var(--text-read)]">Forget {what} for good?</h3>
      <p>I’ll never bring it up again, and I can’t get it back.</p>
      {askAboutMessages && (
        <label className="flex min-h-11 cursor-pointer items-start gap-3">
          <input
            type="checkbox"
            checked={andMessages}
            onChange={(e) => setAndMessages(e.target.checked)}
            className="mt-1.5 size-5 accent-[var(--accent)]"
          />
          <span>
            Also erase the messages it came from
            <span className="block text-[length:var(--text-small)] text-ink-soft">
              Otherwise the words stay in our conversation, and I could learn it
              again from there.
            </span>
          </span>
        </label>
      )}
      <div className="flex flex-wrap gap-3">
        <Button
          variant="danger"
          disabled={busy}
          onClick={() => onForget(askAboutMessages && andMessages)}
        >
          {busy ? "Forgetting…" : "Yes, forget it"}
        </Button>
        <Button variant="quiet" onClick={onKeep}>
          Keep it
        </Button>
      </div>
    </div>
  );
}
