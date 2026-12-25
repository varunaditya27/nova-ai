"use client";

import { useState } from "react";
import { Button } from "@/components/ui/Button";
import { FIELD } from "@/components/ui/EditableLine";
import { checkReceipt } from "@/lib/api/client";
import { longDate } from "@/lib/time";
import type { ReceiptCheck } from "@/lib/api/types";

/** Paste a receipt, and see whether it is one of ours. */
export function CheckReceipt() {
  const [text, setText] = useState("");
  const [found, setFound] = useState<ReceiptCheck | "failed" | null>(null);
  return (
    <form
      className="mt-10 flex max-w-2xl flex-col gap-3"
      onSubmit={(e) => {
        e.preventDefault();
        checkReceipt(text.trim())
          .then(setFound)
          .catch(() => setFound("failed"));
      }}
    >
      <label htmlFor="receipt" className="text-[length:var(--text-read)]">
        Check a receipt
      </label>
      <div className="flex flex-wrap gap-3">
        <input
          id="receipt"
          value={text}
          onChange={(e) => {
            setText(e.target.value);
            setFound(null);
          }}
          placeholder="Paste the full receipt"
          className={`${FIELD} flex-1 basis-72`}
        />
        <Button type="submit" variant="quiet" disabled={!text.trim()}>
          Check
        </Button>
      </div>
      <p role="status" className="min-h-6 text-ink-soft">
        {found === "failed"
          ? "I couldn’t check that just now."
          : found &&
            (found.genuine
              ? `Genuine. Something was forgotten on ${longDate(found.at)}, in ${found.places} ${found.places === 1 ? "place" : "places"}.`
              : "That isn’t a receipt I signed.")}
      </p>
    </form>
  );
}
