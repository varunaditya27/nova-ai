"use client";

import { Mark } from "@/components/ui/Mark";
import { useAwake } from "@/lib/hooks/useHealth";
import { whyResting } from "@/lib/voice";

/** Whether Nova can be reached right now — in plain words, so a failure never reads as a mystery. */
export function Pulse() {
  const { awake, checking, ready } = useAwake();
  if (checking)
    return (
      <p className="text-[length:var(--text-small)] text-mute">Waking up…</p>
    );
  return (
    <p
      className="flex items-start gap-2 text-[length:var(--text-small)] text-ink-soft"
      role="status"
    >
      <Mark size={16} quiet={!awake} mood={awake ? "calm" : "sleepy"} className="mt-0.5" />
      <span>
        {awake
          ? "I’m here."
          : whyResting(ready)}
      </span>
    </p>
  );
}
