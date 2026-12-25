"use client";

import { Button } from "@/components/ui/Button";
import { useToast } from "@/lib/hooks/useToast";

/** A short, readable number for a long signed receipt: first and last characters. */
export function receiptNumber(receipt: string): string {
  return receipt.length <= 16
    ? receipt
    : `${receipt.slice(0, 8)}…${receipt.slice(-6)}`.toUpperCase();
}

/** What you get when Nova forgets something. */
export function Receipt({ receipt, onDone }: { receipt: string; onDone: () => void }) {
  const { toast } = useToast();
  return (
    <div className="flex flex-col gap-5">
      <p className="read">
        It’s gone, and so is everything I had written because of it. The signed
        receipt below proves that something was forgotten, and when, without
        saying what.
      </p>
      <p className="tone-sunk px-5 py-4">
        <span className="block text-[length:var(--text-small)] text-ink-soft">
          Receipt number
        </span>
        <span className="text-[length:var(--text-read)]">
          {receiptNumber(receipt)}
        </span>
      </p>
      <div className="flex flex-wrap gap-3">
        <Button
          variant="quiet"
          onClick={() =>
            navigator.clipboard
              ?.writeText(receipt)
              .then(() =>
                toast("Receipt copied.", "You can check it any time on the Privacy page."),
              )
          }
        >
          Copy full receipt
        </Button>
        <Button onClick={onDone}>Done</Button>
      </div>
    </div>
  );
}
