"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import Link from "next/link";
import { HandHelping } from "lucide-react";
import { Mark } from "@/components/ui/Mark";
import { thinkingLine, type Mood } from "@/lib/voice";
import { Button } from "@/components/ui/Button";
import { groupSittings } from "@/lib/chat/sittings";
import type { StreamState } from "@/lib/chat/streamReducer";
import type { MessageOut } from "@/lib/api/types";
import { cn } from "@/lib/cn";
import { Echoes } from "./Echoes";
import { MessageActions } from "./MessageActions";
import { Prose } from "./Prose";

function clock(iso: string | null): string {
  if (!iso) return "";
  const d = new Date(iso);
  return Number.isNaN(d.getTime())
    ? ""
    : d.toLocaleTimeString([], { hour: "numeric", minute: "2-digit" });
}

/** A reply that landed in the last few seconds makes the stamp hop once, like a signature being pressed. */
function arrivedJustNow(iso: string | null): boolean {
  if (!iso) return false;
  return Date.now() - new Date(iso).getTime() < 8000;
}

/** A reply can take a minute on a small machine, so the line changes while you wait. */
function Thinking({ seed }: { seed: number }) {
  const [n, setN] = useState(0);
  useEffect(() => {
    const timer = setInterval(() => setN((v) => v + 1), 9000);
    return () => clearInterval(timer);
  }, []);
  return thinkingLine(seed + n);
}

/** Nova's name on a reply, sitting on the thread. */
function NovaMark({ mood = "calm" }: { mood?: Mood }) {
  return (
    <span className="absolute left-0 top-0.5" aria-hidden>
      <Mark size={26} mood={mood} />
    </span>
  );
}

function Row({
  message,
  speakingId,
  onSpeak,
}: {
  message: MessageOut;
  speakingId: string | null;
  onSpeak: (m: MessageOut) => void;
}) {
  const mine = message.role === "user";

  if (message.redacted)
    return (
      <p
        id={`msg-${message.message_id}`}
        className={cn(
          "pl-10 italic text-mute sm:pl-14",
          mine && "text-right",
        )}
      >
        {mine ? "Something you asked me to forget." : "My answer, forgotten too."}
      </p>
    );
  const crisis = !mine && message.crisis_active;

  if (mine) {
    return (
      <article
        id={`msg-${message.message_id}`}
        className="group scroll-mt-24 pl-10 sm:pl-14"
      >
        <div className="ml-auto w-fit max-w-[88%]">
          <p className="mb-1 text-right text-[length:var(--text-small)] text-mute">
            You{" "}
            <time className="opacity-0 transition-opacity group-hover:opacity-100 group-focus-within:opacity-100">
              · {clock(message.created_at)}
            </time>
          </p>
          <p className="read whitespace-pre-wrap">{message.content}</p>
          <MessageActions message={message} speaking={false} />
        </div>
      </article>
    );
  }

  return (
    <article
      id={`msg-${message.message_id}`}
      className="group relative scroll-mt-24 pl-10 sm:pl-14"
    >
      <NovaMark mood={arrivedJustNow(message.created_at) ? "happy" : "calm"} />
      <div className={cn(crisis && "tone-sunk px-6 py-5")}>
        <p className="mb-1 text-[length:var(--text-small)] text-mute">
          {crisis
            ? "I’m staying with you"
            : message.from_nova_first
              ? "Nova wrote first"
              : "Nova"}{" "}
          <time className="opacity-0 transition-opacity group-hover:opacity-100 group-focus-within:opacity-100">
            · {clock(message.created_at)}
          </time>
        </p>
        <Prose text={message.content} />
        {crisis && (
          <p className="mt-3 text-[length:var(--text-small)] text-ink-soft">
            If you want someone to talk to right now,{" "}
            <Link
              href="/care"
              className="text-accent underline underline-offset-4"
            >
              here are people you can call
            </Link>
            .
          </p>
        )}
        {message.tool_invoked && (
          <p className="mt-3 flex items-center gap-2 text-[length:var(--text-small)] text-ink-soft">
            <HandHelping size={15} aria-hidden /> I handled this as an errand
            —{" "}
            <Link
              href="/errands"
              className="text-accent underline underline-offset-4"
            >
              see Errands
            </Link>
          </p>
        )}
        <Echoes echoes={message.echoes} />
        <MessageActions
          message={message}
          speaking={speakingId === message.message_id}
          onSpeak={() => onSpeak(message)}
        />
      </div>
    </article>
  );
}

/**
 * The one permanent conversation, read top to bottom. Sittings are separated by a knot on the thread
 * and the day in words; long silences are named ("A week passes.") so time is visible, not hidden.
 */
export function Thread({
  messages,
  pendingUser,
  streaming,
  onTryAgain,
  onTakeBack,
  hasOlder,
  loadingOlder,
  onLoadOlder,
  speakingId,
  onSpeak,
}: {
  messages: MessageOut[];
  pendingUser: string | null;
  streaming: StreamState;
  onTryAgain: () => void;
  onTakeBack: () => void;
  hasOlder: boolean;
  loadingOlder: boolean;
  onLoadOlder: () => void;
  speakingId: string | null;
  onSpeak: (m: MessageOut) => void;
}) {
  const sittings = useMemo(() => groupSittings(messages), [messages]);
  const bottom = useRef<HTMLDivElement>(null);
  const showStreaming =
    streaming.phase === "streaming" || streaming.phase === "error";

  // Follow the end of the conversation, and only that: turning back to older pages changes how many
  // messages there are, and must not throw you back down to the newest one.
  const newest = messages.at(-1)?.message_id;
  useEffect(() => {
    bottom.current?.scrollIntoView({ block: "end" });
  }, [newest, pendingUser, streaming.text, streaming.phase]);

  return (
    <div className="relative">
      {/* The thread: one continuous line the whole conversation hangs on. */}
      <span
        aria-hidden
        className="absolute bottom-0 left-[13px] top-2 w-[3px] bg-sunk"
      />

      {hasOlder && (
        <div className="relative pb-8 pl-10 sm:pl-14">
          <Button variant="quiet" onClick={onLoadOlder} disabled={loadingOlder}>
            {loadingOlder
              ? "Flipping back through the pages…"
              : "Flip back to earlier pages"}
          </Button>
        </div>
      )}

      <div className="flex flex-col gap-9">
        {sittings.map((s) => (
          <section
            key={s.key}
            aria-label={s.heading}
            className="flex flex-col gap-7"
          >
            {s.passage && (
              <p className="relative py-4 pl-10 italic text-mute sm:pl-14">
                <span
                  aria-hidden
                  className="absolute left-[6px] top-1/2 size-[10px] -translate-y-1/2  bg-ground ring-[3px] ring-sunk"
                />
                {s.passage}
              </p>
            )}
            <h2 className="relative pl-10 font-body text-[length:var(--text-small)] font-normal tracking-normal text-ink-soft sm:pl-14">
              <span
                aria-hidden
                className="absolute left-[3px] top-1/2 size-4 -translate-y-1/2  bg-accent"
              />
              {s.heading}
            </h2>
            {s.messages.map((m) => (
              <Row
                key={m.message_id}
                message={m}
                speakingId={speakingId}
                onSpeak={onSpeak}
              />
            ))}
          </section>
        ))}

        {pendingUser && (
          <article className="pl-10 sm:pl-14">
            <div className="ml-auto w-fit max-w-[88%]">
              <p className="mb-1 text-right text-[length:var(--text-small)] text-mute">
                You
              </p>
              <p className="read whitespace-pre-wrap">{pendingUser}</p>
            </div>
          </article>
        )}

        {showStreaming && (
          <article
            className="relative pl-10 sm:pl-14"
            aria-live="polite"
            aria-busy={streaming.phase === "streaming"}
          >
            <NovaMark
              mood={
                streaming.phase === "error"
                  ? "lost"
                  : streaming.text
                    ? "calm"
                    : "thinking"
              }
            />
            <p className="mb-1 text-[length:var(--text-small)] text-mute">
              {streaming.text || streaming.phase === "error"
                ? "Nova"
                : <Thinking seed={messages.length} />}
            </p>
            {streaming.text && (
              <Prose text={streaming.text} />
            )}
            {streaming.phase === "error" && (
              <div role="alert">
                <p className="read max-w-[62ch]">{streaming.error}</p>
                <div className="mt-3 flex flex-wrap gap-3">
                  <Button onClick={onTryAgain}>Try again</Button>
                  <Button variant="quiet" onClick={onTakeBack}>
                    Change it first
                  </Button>
                </div>
              </div>
            )}
          </article>
        )}
      </div>
      {/* The composer floats over the end of the page; leave room for it when scrolling here. */}
      <div ref={bottom} className="h-2 scroll-mb-64 lg:scroll-mb-44" />
    </div>
  );
}
