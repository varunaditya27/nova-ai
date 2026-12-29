"use client";

import Link from "next/link";
import { EditableLine } from "@/components/ui/EditableLine";
import { Empty, Skeleton, Trouble } from "@/components/ui/States";
import { useSessions, useSittingNote } from "@/lib/hooks/useNovaState";
import { useToast } from "@/lib/hooks/useToast";
import { longDate } from "@/lib/time";

/** What each conversation was about, as Nova noted it afterwards. She reads the last few before you talk again. */
export function Talks() {
  const q = useSessions();
  const fix = useSittingNote();
  const { toast } = useToast();
  if (q.isLoading) return <Skeleton lines={4} />;
  if (q.isError)
    return <Trouble what="Our conversations couldn’t be loaded just now." onRetry={() => q.refetch()} />;
  const talks = (q.data ?? []).filter((s) => s.note);
  if (talks.length === 0) return <Empty kind="talks" />;
  return (
    <ol className="flex max-w-3xl flex-col gap-8">
      {talks.map((s) => (
        <li key={s.session_key} className="rule-top pt-4">
          <p className="mb-2 flex flex-wrap items-baseline justify-between gap-x-6 text-[length:var(--text-small)] text-ink-soft">
            <span>{longDate(s.ended_at)}</span>
            {s.first_message_id && (
              <Link
                href={`/?m=${s.first_message_id}`}
                className="underline underline-offset-4 hover:text-ink"
                aria-label={`Read it again: ${longDate(s.ended_at)}`}
              >
                Read it again
              </Link>
            )}
          </p>
          <EditableLine
            key={s.note}
            text={s.note}
            label="this note"
            onSave={(note) =>
              fix.mutate(
                { key: s.session_key, note },
                {
                  onSuccess: () => toast("Corrected. Thank you."),
                  onError: () => toast("That didn’t stick.", "Nothing was changed. Please try again."),
                },
              )
            }
          />
        </li>
      ))}
    </ol>
  );
}
