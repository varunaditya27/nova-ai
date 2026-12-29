"use client";

import { useState } from "react";
import { Button } from "@/components/ui/Button";
import { FIELD } from "@/components/ui/EditableLine";

/** Asked for once, used once, and never kept. */
export function Passphrase({
  label,
  action,
  busy,
  fresh = false,
  onGive,
  onLeave,
}: {
  label: string;
  action: string;
  busy: boolean;
  /** A new one, so it has to be long enough. */
  fresh?: boolean;
  onGive: (passphrase: string) => void;
  onLeave: () => void;
}) {
  const [value, setValue] = useState("");
  return (
    <form
      className="tone-sunk mt-5 flex flex-col gap-4 px-6 py-5"
      onSubmit={(e) => {
        e.preventDefault();
        onGive(value);
      }}
    >
      <label htmlFor="passphrase">{label}</label>
      <input
        id="passphrase"
        type="password"
        autoFocus
        autoComplete={fresh ? "new-password" : "off"}
        value={value}
        onChange={(e) => setValue(e.target.value)}
        className={`${FIELD} bg-ground`}
      />
      <div className="flex flex-wrap gap-3">
        <Button type="submit" disabled={busy || value.length < 8}>
          {busy ? "One moment…" : action}
        </Button>
        <Button type="button" variant="quiet" onClick={onLeave}>
          Never mind
        </Button>
      </div>
    </form>
  );
}
