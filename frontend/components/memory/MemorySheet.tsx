"use client";

import { useState } from "react";
import { Button } from "@/components/ui/Button";
import { FIELD } from "@/components/ui/EditableLine";
import { ForgetConfirm } from "@/components/ui/ForgetConfirm";
import { Receipt } from "@/components/ui/Receipt";
import { Sheet } from "@/components/ui/Sheet";
import { Skeleton, Trouble } from "@/components/ui/States";
import { useCorrectMemory, useDeleteMemory, useMemoryDetail } from "@/lib/hooks/useVault";
import { useToYou } from "@/lib/hooks/useToYou";
import { useToast } from "@/lib/hooks/useToast";
import { longDate, relativeTime } from "@/lib/time";
import type { MemoryOut } from "@/lib/api/types";

/** How a memory is faring, in a sentence rather than a decimal. */
export function standing(m: Pick<MemoryOut, "kept_for_good" | "faded" | "importance">): string {
  if (m.kept_for_good) return "I’m keeping this one for good.";
  if (m.faded) return "This has faded. I’ll still remember if you bring it up.";
  if (m.importance >= 0.95) return "This is one of the big ones. It won’t fade.";
  if (m.importance >= 0.7) return "This matters. I’ll hold on to it for a long time.";
  return "A small thing. It will fade if it never comes up again.";
}

function Reword({ memory, onDone }: { memory: MemoryOut; onDone: () => void }) {
  const [text, setText] = useState(memory.summary);
  const correct = useCorrectMemory();
  const { toast } = useToast();
  return (
    <form
      className="flex flex-col gap-3"
      onSubmit={(e) => {
        e.preventDefault();
        correct.mutate(
          { id: memory.memory_id, correction: { correction_type: "edit", new_content: text.trim() } },
          {
            onSuccess: () => {
              toast("Corrected. I’ll remember it your way.");
              onDone();
            },
            onError: () => toast("That didn’t stick.", "Nothing was changed. Please try again."),
          },
        );
      }}
    >
      <label htmlFor="reword" className="text-ink-soft">
        How it really was
      </label>
      <textarea
        id="reword"
        autoFocus
        rows={4}
        maxLength={500}
        value={text}
        onChange={(e) => setText(e.target.value)}
        className={`read ${FIELD}`}
      />
      <div className="flex gap-3">
        <Button type="submit" disabled={!text.trim() || correct.isPending}>
          Keep these words
        </Button>
        <Button type="button" variant="quiet" onClick={onDone}>
          Never mind
        </Button>
      </div>
    </form>
  );
}

/** Something that only matters for a while: a gate code, a surprise that will be out by June. */
function ForgetLater({ id, onDone }: { id: string; onDone: () => void }) {
  const [day, setDay] = useState("");
  const correct = useCorrectMemory();
  const { toast } = useToast();
  return (
    <form
      className="flex flex-col gap-3"
      onSubmit={(e) => {
        e.preventDefault();
        correct.mutate(
          { id, correction: { correction_type: "expire", expiry_date: day } },
          {
            onSuccess: () => {
              toast(`I’ll forget it on ${longDate(day)}.`);
              onDone();
            },
            onError: () => toast("That didn’t stick.", "Nothing was changed. Please try again."),
          },
        );
      }}
    >
      <label htmlFor="later" className="text-ink-soft">
        The day I should forget it
      </label>
      <input
        id="later"
        type="date"
        required
        autoFocus
        value={day}
        onChange={(e) => setDay(e.target.value)}
        className={FIELD}
      />
      <div className="flex gap-3">
        <Button type="submit" disabled={!day || correct.isPending}>
          Forget it then
        </Button>
        <Button type="button" variant="quiet" onClick={onDone}>
          Never mind
        </Button>
      </div>
    </form>
  );
}

/** One memory in full: read it, put it right, keep it for good, or make Nova forget it. */
export function MemorySheet({ id, onClose }: { id: string | null; onClose: () => void }) {
  const q = useMemoryDetail(id);
  const toYou = useToYou();
  const forget = useDeleteMemory();
  const correct = useCorrectMemory();
  const { toast } = useToast();
  const [doing, setDoing] = useState<null | "reword" | "later" | "forget">(null);
  const [receipt, setReceipt] = useState<string | null>(null);

  const close = () => {
    setDoing(null);
    setReceipt(null);
    onClose();
  };
  const m = q.data;
  const keep = (kind: "anchor" | "downgrade", said: string) =>
    m && correct.mutate({ id: m.memory_id, correction: { correction_type: kind } }, { onSuccess: () => toast(said) });

  return (
    <Sheet open={Boolean(id)} onClose={close} title={receipt ? "Forgotten" : "A memory"}>
      {receipt ? (
        <Receipt receipt={receipt} onDone={close} />
      ) : q.isLoading ? (
        <Skeleton lines={4} />
      ) : q.isError || !m ? (
        <Trouble
          what="That memory couldn’t be opened. It may already have been forgotten."
          onRetry={() => q.refetch()}
        />
      ) : (
        <div className="flex flex-col gap-6">
          {doing === "reword" ? (
            <Reword memory={m} onDone={() => setDoing(null)} />
          ) : (
            <p className="read whitespace-pre-wrap">{toYou(m.summary)}</p>
          )}
          <p className="text-ink-soft">
            From {longDate(m.created_at)} ({relativeTime(m.created_at)}). {standing(m)}
            {m.forget_on && ` I’ll forget it on ${longDate(m.forget_on)}, as you asked.`}
          </p>
          {m.topic_tags.length > 0 && (
            <p className="text-ink-soft">
              About: <span className="text-ink">{m.topic_tags.join(", ")}</span>
            </p>
          )}

          {doing === null && (
            <div className="flex flex-wrap gap-3 pt-4">
              <Button variant="quiet" onClick={() => setDoing("reword")}>
                That’s not quite right
              </Button>
              {!m.kept_for_good && (
                <Button variant="quiet" onClick={() => keep("anchor", "Pinned. This one stays.")}>
                  Keep this for good
                </Button>
              )}
              {m.importance >= 0.7 && (
                <Button variant="quiet" onClick={() => keep("downgrade", "Noted. I’ll let it fade.")}>
                  It’s not a big deal
                </Button>
              )}
              <Button variant="quiet" onClick={() => setDoing("later")}>
                Forget it later
              </Button>
              <Button variant="quiet" onClick={() => setDoing("forget")}>
                Forget this
              </Button>
            </div>
          )}
          {doing === "later" && <ForgetLater id={m.memory_id} onDone={() => setDoing(null)} />}
          {doing === "forget" && (
            <ForgetConfirm
              what="this memory"
              askAboutMessages
              busy={forget.isPending}
              onKeep={() => setDoing(null)}
              onForget={(andMessages) =>
                forget.mutate(
                  { id: m.memory_id, andMessages },
                  {
                    onSuccess: (r) => setReceipt(r.receipt),
                    onError: () => toast("I couldn’t forget that", "Nothing was changed. Please try again."),
                  },
                )
              }
            />
          )}
        </div>
      )}
    </Sheet>
  );
}
