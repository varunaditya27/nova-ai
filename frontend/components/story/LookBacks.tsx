"use client";

import { Empty, Skeleton, Trouble } from "@/components/ui/States";
import { useLookBacks } from "@/lib/hooks/useLife";
import { longDate } from "@/lib/time";

/** Anniversaries and milestones: what was going on then, and what is different now. */
export function LookBacks() {
  const q = useLookBacks();
  if (q.isLoading) return <Skeleton lines={4} />;
  if (q.isError)
    return <Trouble what="The look-backs couldn’t be loaded just now." onRetry={() => q.refetch()} />;
  const packets = q.data ?? [];
  if (packets.length === 0) return <Empty kind="lookBacks" />;
  return (
    <ol className="flex max-w-3xl flex-col gap-14">
      {packets.map((p) => (
        <li key={p.packet_id} className="rule-top pt-5">
          {p.reference_date && (
            <p className="text-[length:var(--text-small)] text-ink-soft">
              Around {longDate(p.reference_date)}
            </p>
          )}
          <h2 className="mt-1 text-[length:var(--text-title)]">{p.headline}</h2>
          <p className="read mt-3 whitespace-pre-wrap">{p.narrative}</p>
          {p.questions.map((question) => (
            <p key={question} className="read mt-4 italic text-ink-soft">
              {question}
            </p>
          ))}
        </li>
      ))}
    </ol>
  );
}
