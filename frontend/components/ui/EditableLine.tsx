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
  const long = text.length > 120; // more than a line is edited in a box
  const Box = long ? "textarea" : "input";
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
      <Box
        autoFocus
        value={draft}
        maxLength={long ? 1000 : 300}
        rows={long ? 4 : undefined}
        onChange={(e: React.ChangeEvent<HTMLInputElement | HTMLTextAreaElement>) => setDraft(e.target.value)}
        onKeyDown={(e: React.KeyboardEvent) => e.key === "Escape" && close()}
        aria-label={`New words for ${label}`}
        className={`${FIELD} flex-1 ${long ? "basis-full" : "basis-72"}`}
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
