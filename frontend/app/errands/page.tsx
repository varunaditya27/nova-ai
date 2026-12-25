"use client";

import { PendingCard } from "@/components/errands/PendingCard";
import { Records } from "@/components/errands/Records";
import { NOTES } from "@/lib/voice";
import { Page } from "@/components/ui/Page";
import { Button } from "@/components/ui/Button";
import { Empty, Skeleton, Trouble } from "@/components/ui/States";
import {
  useToolActions,
  usePendingTools,
  useToolHistory,
} from "@/lib/hooks/useTools";
import { useToast } from "@/lib/hooks/useToast";
import { operationPhrase, outcomeWords, toolName } from "@/lib/errands";

/** Errands: the reminders and notes Nova keeps for you, and what she has done with them. */
export default function Errands() {
  const pending = usePendingTools();
  const history = useToolHistory();
  const { undo } = useToolActions();
  const { toast } = useToast();
  const waiting = pending.data ?? [];
  const done = [...(history.data ?? [])].reverse();

  return (
    <Page
      title="Errands"
      note={NOTES.errands}
      intro="Reminders and notes. Ask me in conversation, or add them here. A reminder arrives in our conversation when its time comes, while Nova is running."
    >
      {waiting.length > 0 && (
        <section aria-labelledby="waiting" className="mb-16">
          <h2
            id="waiting"
            className="rule-top pt-4 mb-5 text-[length:var(--text-read)]"
          >
            Waiting for your OK
          </h2>
          <ul className="flex max-w-2xl flex-col gap-4">
            {waiting.map((e) => (
              <li key={e.request_id}>
                <PendingCard item={e} />
              </li>
            ))}
          </ul>
        </section>
      )}

      <div className="mb-20 grid gap-16 lg:grid-cols-2">
        <Records kind="reminders" />
        <Records kind="notes" />
      </div>

      <section aria-labelledby="done">
        <h2
          id="done"
          className="rule-top pt-4 mb-5 text-[length:var(--text-read)]"
        >
          What I’ve done for you
        </h2>
        {history.isLoading ? (
          <Skeleton lines={3} />
        ) : history.isError ? (
          <Trouble
            what="The list of past errands couldn’t be loaded just now."
            onRetry={() => history.refetch()}
          />
        ) : done.length === 0 ? (
          <Empty kind="errands" />
        ) : (
          <ul className="flex max-w-3xl flex-col gap-7">
            {done.map((a) => {
              const worked = a.outcome === "success" || a.outcome === "ok";
              return (
                <li key={a.action_id} className="rule-top grid gap-1 pt-5">
                  <p className="text-[length:var(--text-small)] text-ink-soft">
                    {toolName(a.tool_name)} · {operationPhrase(a.operation)}
                  </p>
                  <p className="read">
                    {a.result_summary || "No details were kept."}
                  </p>
                  <div className="flex items-center gap-4">
                    <span className="text-[length:var(--text-small)]">
                      {outcomeWords(a.outcome, a.undone)}
                    </span>
                    {worked && !a.undone && (
                      <Button
                        variant="text"
                        className="min-h-9"
                        disabled={undo.isPending}
                        onClick={() =>
                          undo.mutate(a.action_id, {
                            onSuccess: (r) =>
                              toast(
                                r.undone
                                  ? "Undone. As if it never happened."
                                  : "That one can’t be undone.",
                                r.undone ? undefined : "It stays as it is.",
                              ),
                            onError: () =>
                              toast(
                                "I couldn’t undo that",
                                "Please try again.",
                              ),
                          })
                        }
                      >
                        Undo
                      </Button>
                    )}
                  </div>
                </li>
              );
            })}
          </ul>
        )}
      </section>
    </Page>
  );
}
