"use client";

import { useState, type ReactNode } from "react";
import { Button } from "@/components/ui/Button";
import { EditableLine, FIELD } from "@/components/ui/EditableLine";
import { Skeleton, Trouble } from "@/components/ui/States";
import { useCorrections, useKnowledge } from "@/lib/hooks/useKnowledge";
import { useToast } from "@/lib/hooks/useToast";
import { relativeTime } from "@/lib/time";
import { useToYou } from "@/lib/hooks/useToYou";
import { inHerWords } from "@/lib/voice";

function Group({ id, title, empty, children }: { id: string; title: string; empty?: string; children?: ReactNode }) {
  return (
    <section aria-labelledby={id} className="max-w-3xl">
      <h2 id={id} className="rule-top mb-4 pt-4 text-[length:var(--text-read)] text-ink-soft">
        {title}
      </h2>
      {children || <p className="text-ink-soft">{empty}</p>}
    </section>
  );
}

/** A line with one thing to do to it, asked for twice so a slip of the hand costs nothing. */
function Remove({ what, label, onRemove }: { what: string; label: string; onRemove: () => void }) {
  const [sure, setSure] = useState(false);
  return (
    <Button
      variant="text"
      className={`min-h-9 text-[length:var(--text-small)] ${sure ? "text-danger" : ""}`}
      aria-label={`${sure ? "Really f" : "F"}orget ${label}: ${what}`}
      onBlur={() => setSure(false)}
      onClick={() => (sure ? onRemove() : setSure(true))}
    >
      {sure ? "Really forget?" : "Forget"}
    </Button>
  );
}

/** Everything Nova holds about you as things she simply knows, and the means to change any of it. */
export function Known() {
  const q = useKnowledge();
  const toYou = useToYou();
  const fix = useCorrections();
  const { toast } = useToast();
  const [telling, setTelling] = useState("");

  if (q.isLoading) return <Skeleton lines={5} />;
  if (q.isError || !q.data)
    return <Trouble what="I couldn’t open what I know just now." onRetry={() => q.refetch()} />;
  const k = q.data;
  const failed = { onError: () => toast("That didn’t stick.", "Nothing was changed. Please try again.") };
  const gone = { ...failed, onSuccess: () => toast("Forgotten.") };

  return (
    <div className="flex flex-col gap-14">
      <Group id="known-name" title="What I call you">
        <EditableLine
          key={k.name}
          text={k.name ?? "I don’t know your name yet."}
          label="your name"
          onSave={(name) => fix.name.mutate(name, { ...failed, onSuccess: () => toast(`${name} it is.`) })}
        />
      </Group>

      <Group id="known-facts" title="What I know about you">
        <ul className="mb-6 flex flex-col">
          {k.facts.map((f) => (
            <li key={f.memory_id} className="border-b border-[var(--rule)] py-3">
              <EditableLine
                text={f.statement}
                label="this fact"
                onSave={(text) =>
                  fix.edit.mutate({ id: f.memory_id, text }, { ...failed, onSuccess: () => toast("Corrected. Thank you.") })
                }
              >
                <Remove what={f.statement} label="this fact" onRemove={() => fix.forget.mutate(f.memory_id, gone)} />
              </EditableLine>
              {f.learned_at && (
                <p className="text-[length:var(--text-small)] text-mute">
                  You told me {relativeTime(f.learned_at)}
                  {f.times_confirmed > 1 ? `, and it has come up ${f.times_confirmed} times` : ""}
                </p>
              )}
              {f.earlier.length > 0 && (
                <p className="text-[length:var(--text-small)] text-mute">
                  Before that, until {relativeTime(f.earlier[0].until)}: {f.earlier[0].statement}
                </p>
              )}
            </li>
          ))}
          {k.facts.length === 0 && (
            <li className="text-ink-soft">
              Nothing yet. I pick things up as we talk, or you can just tell me here.
            </li>
          )}
        </ul>
        <form
          className="flex flex-wrap gap-3"
          onSubmit={(e) => {
            e.preventDefault();
            if (telling.trim())
              fix.add.mutate(telling.trim(), {
                ...failed,
                onSuccess: () => {
                  setTelling("");
                  toast("Written down.");
                },
              });
          }}
        >
          <label htmlFor="tell" className="sr-only">
            Something you want me to know
          </label>
          <input
            id="tell"
            value={telling}
            maxLength={300}
            onChange={(e) => setTelling(e.target.value)}
            placeholder="Like “I’m vegetarian”"
            className={`${FIELD} flex-1 basis-72`}
          />
          <Button type="submit" disabled={!telling.trim() || fix.add.isPending}>
            Tell me
          </Button>
        </form>
      </Group>

      {k.used_to_be.length > 0 && (
        <Group id="known-then" title="What used to be true">
          <p className="mb-4 max-w-2xl text-ink-soft">
            I don’t bring these up. I keep them for when you ask.
          </p>
          <ul className="flex flex-col">
            {k.used_to_be.map((f) => (
              <li
                key={f.memory_id}
                className="flex flex-wrap items-baseline justify-between gap-x-6 border-b border-[var(--rule)] py-3"
              >
                <p className="read flex-1 basis-72">
                  {toYou(f.statement)}
                  <span className="block text-[length:var(--text-small)] text-mute">
                    Until {relativeTime(f.until)}
                  </span>
                </p>
                <Remove what={f.statement} label="this" onRemove={() => fix.forget.mutate(f.memory_id, gone)} />
              </li>
            ))}
          </ul>
        </Group>
      )}

      <Group
        id="known-now"
        title="What’s going on in your life"
        empty="Nothing ongoing that I know of."
      >
        {k.ongoing.length > 0 && (
          <ul className="flex flex-col">
            {k.ongoing.map((s) => (
              <li
                key={s.situation_id}
                className="flex flex-wrap items-baseline justify-between gap-x-6 gap-y-1 border-b border-[var(--rule)] py-3"
              >
                <p className="read min-w-0 flex-1 basis-72">
                  {s.description}
                  {s.started_at && (
                    <span className="block text-[length:var(--text-small)] text-mute">
                      Since {relativeTime(s.started_at)}
                    </span>
                  )}
                </p>
                <div className="flex gap-5">
                  <Button
                    variant="text"
                    className="min-h-9 text-[length:var(--text-small)]"
                    aria-label={`This is over: ${s.description}`}
                    onClick={() =>
                      fix.over.mutate(s.situation_id, { ...failed, onSuccess: () => toast("Good to know. Closed.") })
                    }
                  >
                    That’s over
                  </Button>
                  <Remove
                    what={s.description}
                    label="this"
                    onRemove={() => fix.forgetOngoing.mutate(s.situation_id, gone)}
                  />
                </div>
              </li>
            ))}
          </ul>
        )}
      </Group>

      <Group
        id="known-care"
        title="How you like to be treated"
        empty="Tell me what helps when things are hard, and what to leave alone. I’ll keep to it."
      >
        {k.helps.length + k.upsets.length > 0 && (
          <ul className="flex flex-col">
            {k.helps.length > 0 && (
              <li className="flex flex-wrap items-baseline justify-between gap-x-6 border-b border-[var(--rule)] py-3">
                <p className="read flex-1 basis-72">What helps: {k.helps.join("; ")}</p>
                <Remove what={k.helps.join("; ")} label="what helps" onRemove={() => fix.forgetHelps.mutate(undefined, gone)} />
              </li>
            )}
            {k.upsets.map((u) => (
              <li
                key={u.trigger_id}
                className="flex flex-wrap items-baseline justify-between gap-x-6 border-b border-[var(--rule)] py-3"
              >
                <p className="read flex-1 basis-72">I avoid: {u.description}</p>
                <Remove what={u.description} label="this" onRemove={() => fix.forgetUpset.mutate(u.trigger_id, gone)} />
              </li>
            ))}
          </ul>
        )}
      </Group>

      {k.noticed.length > 0 && (
        <Group id="known-noticed" title="What I’ve noticed">
          <ul className="flex flex-col gap-2">
            {k.noticed.map((n) => (
              <li key={n} className="read">
                {toYou(n)}
              </li>
            ))}
          </ul>
        </Group>
      )}

      <Group id="known-self" title="What I believe about myself">
        <p className="mb-4 max-w-2xl text-ink-soft">
          These are mine, but talking with you can change them. If one is wrong, tell me in conversation.
        </p>
        <ul className="flex flex-col gap-2">
          {k.nova_believes.map((b) => (
            <li key={b.statement} className="read">
              {inHerWords(b.statement).replace(/\.$/, "")}.
              {b.used_to_think && b.changed_at && (
                <span className="block text-[length:var(--text-small)] text-mute">
                  Until {relativeTime(b.changed_at)} I would have said: {inHerWords(b.used_to_think).replace(/\.$/, "")}.
                </span>
              )}
            </li>
          ))}
        </ul>
      </Group>
    </div>
  );
}
