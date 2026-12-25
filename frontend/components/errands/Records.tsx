"use client";

import { useState } from "react";
import { Button } from "@/components/ui/Button";
import { FIELD } from "@/components/ui/EditableLine";
import { Skeleton, Trouble } from "@/components/ui/States";
import { useRecords } from "@/lib/hooks/useTools";
import { useToast } from "@/lib/hooks/useToast";
import { dueWords } from "@/lib/time";

const WORDS = {
  reminders: {
    title: "What I’ll remind you about",
    empty: "Nothing set. Tell me “remind me to call the bank tomorrow at 5”, or add one here.",
    placeholder: "What should I remind you about?",
    add: "Remind me",
    done: "Done",
  },
  notes: {
    title: "Notes I’m keeping for you",
    empty: "No notes yet. Tell me “take a note: ask Prof. Rao about the project”, or write one here.",
    placeholder: "Write it down here",
    add: "Keep it",
    done: "Finished with it",
  },
} as const;

/** Tomorrow at nine, as a datetime-local value on this device's clock. */
function tomorrowMorning(): string {
  const d = new Date();
  d.setDate(d.getDate() + 1);
  d.setHours(9, 0, 0, 0);
  return new Date(d.getTime() - d.getTimezoneOffset() * 60_000).toISOString().slice(0, 16);
}

/** The reminders or notes Nova is holding: add one, tick it off, throw it away. */
export function Records({ kind }: { kind: keyof typeof WORDS }) {
  const w = WORDS[kind];
  const { list, add, change } = useRecords(kind);
  const { toast } = useToast();
  const [text, setText] = useState("");
  const [due, setDue] = useState("");
  const failed = { onError: () => toast("That didn’t work.", "Nothing was changed. Please try again.") };

  return (
    <section aria-labelledby={kind}>
      <h2 id={kind} className="rule-top mb-5 pt-4 text-[length:var(--text-read)]">
        {w.title}
      </h2>
      {list.isLoading ? (
        <Skeleton lines={2} />
      ) : list.isError ? (
        <Trouble what="This list couldn’t be loaded just now." onRetry={() => list.refetch()} />
      ) : (
        <ul className="mb-6 flex flex-col">
          {list.data?.length === 0 && <li className="text-ink-soft">{w.empty}</li>}
          {list.data?.map((r) => (
            <li
              key={r.record_id}
              className="flex flex-wrap items-baseline justify-between gap-x-6 gap-y-1 border-b border-[var(--rule)] py-3"
            >
              <p className="read min-w-0 flex-1 basis-56 whitespace-pre-wrap">
                {r.text}
                {r.due_at && (
                  <span className="block text-[length:var(--text-small)] text-ink-soft">{dueWords(r.due_at)}</span>
                )}
              </p>
              <div className="flex gap-5">
                <Button
                  variant="text"
                  className="min-h-9 text-[length:var(--text-small)]"
                  aria-label={`${w.done}: ${r.text}`}
                  onClick={() => change.mutate({ id: r.record_id, operation: "complete" }, failed)}
                >
                  {w.done}
                </Button>
                <Button
                  variant="text"
                  className="min-h-9 text-[length:var(--text-small)]"
                  aria-label={`Remove: ${r.text}`}
                  onClick={() => change.mutate({ id: r.record_id, operation: "delete" }, failed)}
                >
                  Remove
                </Button>
              </div>
            </li>
          ))}
        </ul>
      )}
      <form
        className="flex flex-wrap gap-3"
        onSubmit={(e) => {
          e.preventDefault();
          add.mutate(
            { text: text.trim(), due: kind === "reminders" ? due || tomorrowMorning() : undefined },
            {
              ...failed,
              onSuccess: () => {
                setText("");
                setDue("");
              },
            },
          );
        }}
      >
        <label htmlFor={`${kind}-text`} className="sr-only">
          {w.placeholder}
        </label>
        <input
          id={`${kind}-text`}
          value={text}
          maxLength={300}
          onChange={(e) => {
            setText(e.target.value);
            if (kind === "reminders" && !due) setDue(tomorrowMorning());
          }}
          placeholder={w.placeholder}
          className={`${FIELD} flex-1 basis-56`}
        />
        {kind === "reminders" && (
          <>
            <label htmlFor="reminder-due" className="sr-only">
              When
            </label>
            <input
              id="reminder-due"
              type="datetime-local"
              value={due}
              onChange={(e) => setDue(e.target.value)}
              className={`${FIELD} w-auto`}
            />
          </>
        )}
        <Button type="submit" disabled={!text.trim() || add.isPending}>
          {w.add}
        </Button>
      </form>
    </section>
  );
}
