"use client";

import { useState } from "react";
import { Button } from "@/components/ui/Button";

export const FIELD =
  "min-h-11 w-full fold-sm bg-sunk px-5 py-2.5 outline-none placeholder:text-mute focus-visible:ring-2 focus-visible:ring-accent";

/** One line you can put right in place: read it, open it, change the words, keep them. */
export function EditableLine({
  text,
  label,
  onSave,
  startOpen = false,
  onCancel,
  children,
}: {
  text: string;
  /** What is being edited, for people who can't see it: "this fact". */
  label: string;
  onSave: (text: string) => void;
  startOpen?: boolean;
  onCancel?: () => void;
  /** Other things to do with the line, beside "Change". */
  children?: React.ReactNode;
}) {
  const [open, setOpen] = useState(startOpen);
  const [draft, setDraft] = useState(text);
  const close = () => {
    setOpen(false);
    onCancel?.();
  };
  if (!open)
    return (
      <div className="flex flex-wrap items-baseline justify-between gap-x-6 gap-y-1">
        <p className="read min-w-0 flex-1 basis-72">{text}</p>
        <div className="flex gap-5">
          <Button
            variant="text"
            className="min-h-9 text-[length:var(--text-small)]"
            onClick={() => {
              setDraft(text);
              setOpen(true);
            }}
            aria-label={`Change ${label}: ${text}`}
          >
            Change
          </Button>
          {children}
        </div>
      </div>
    );
  return (
    <form
      className="flex flex-wrap items-center gap-3"
      onSubmit={(e) => {
        e.preventDefault();
        const next = draft.trim();
        if (next && next !== text) onSave(next);
        close();
      }}
    >
      <input
        autoFocus
        value={draft}
        maxLength={300}
        onChange={(e) => setDraft(e.target.value)}
        onKeyDown={(e) => e.key === "Escape" && close()}
        aria-label={`New words for ${label}`}
        className={`${FIELD} flex-1 basis-72`}
      />
      <Button type="submit" disabled={!draft.trim()}>
        Keep
      </Button>
      <Button type="button" variant="quiet" onClick={close}>
        Never mind
      </Button>
    </form>
  );
}
