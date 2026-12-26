"use client";

import { Suspense, useState } from "react";
import { NOTES } from "@/lib/voice";
import { useRouter, useSearchParams } from "next/navigation";
import { useQuery } from "@tanstack/react-query";
import { Search } from "lucide-react";
import { Known } from "@/components/memory/Known";
import { MemorySheet } from "@/components/memory/MemorySheet";
import { Page } from "@/components/ui/Page";
import { Tabs } from "@/components/ui/Tabs";
import { Empty, Skeleton, Trouble } from "@/components/ui/States";
import { searchMemory } from "@/lib/api/client";
import { useIntegrity, useMemoryAudit } from "@/lib/hooks/useVault";
import { useToYou } from "@/lib/hooks/useToYou";
import { relativeTime } from "@/lib/time";
import type { MemoryOut } from "@/lib/api/types";

type Tab = "known" | "events";

function Entry({ m, onOpen }: { m: MemoryOut; onOpen: (id: string) => void }) {
  const toYou = useToYou();
  return (
    <li className="rule-top">
      <button
        onClick={() => onOpen(m.memory_id)}
        className="group block w-full px-5 py-4 text-left transition-colors hover:bg-surface"
      >
        <p className="read">{toYou(m.summary)}</p>
        <p className="mt-1 text-[length:var(--text-small)] text-ink-soft">
          {relativeTime(m.created_at)}
          {m.topic_tags.length > 0
            ? ` · ${m.topic_tags.slice(0, 3).join(", ")}`
            : ""}
          {m.kept_for_good ? " · kept for good" : m.faded ? " · faded" : ""}
        </p>
      </button>
    </li>
  );
}

function Integrity() {
  const q = useIntegrity();
  if (q.isLoading || !q.data) return null;
  const ok = q.data.status === "INTACT";
  return (
    <p role="status" className="mt-16 max-w-2xl text-ink-soft">
      {ok
        ? "Nothing here has been changed since I wrote it. "
        : "Something in these records doesn’t add up. It may have been changed outside me. See Privacy for details. "}
      <button
        onClick={() => q.refetch()}
        className="text-accent underline underline-offset-4"
      >
        Check again
      </button>
    </p>
  );
}

function Ask({ onOpen }: { onOpen: (id: string) => void }) {
  const [text, setText] = useState("");
  const [asked, setAsked] = useState("");
  const q = useQuery({
    queryKey: ["ask", asked],
    queryFn: () => searchMemory(asked, 6),
    enabled: asked.length > 0,
  });
  return (
    <section aria-labelledby="ask" className="mb-12">
      <h2
        id="ask"
        className="rule-top pt-4 mb-3 text-[length:var(--text-read)]"
      >
        Ask me what I remember
      </h2>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          setAsked(text.trim());
        }}
        className="tone flex items-center gap-3 fold-sm px-5 py-2"
      >
        <Search size={18} aria-hidden className="text-ink-soft" />
        <label htmlFor="ask-input" className="sr-only">
          Describe a moment or topic
        </label>
        <input
          id="ask-input"
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder="Try “the time I was scared” or “my exam”"
          className="min-h-11 min-w-0 flex-1 bg-transparent outline-none placeholder:text-mute"
        />
        <button
          type="submit"
          disabled={!text.trim()}
          className="min-h-11 shrink-0 fold-sm bg-accent px-6 text-accent-ink disabled:opacity-50"
        >
          Ask
        </button>
      </form>
      {asked && (
        <div className="mt-5">
          {q.isLoading ? (
            <Skeleton lines={2} />
          ) : q.isError ? (
            <Trouble
              what="I couldn’t search my memory just now."
              onRetry={() => q.refetch()}
            />
          ) : (q.data ?? []).length === 0 ? (
            <p className="text-ink-soft">
              Nothing close to “{asked}”. Try describing it differently: I search
              by meaning, not exact words.
            </p>
          ) : (
            <ul className="flex flex-col">
              {q.data?.map((m) => (
                <Entry key={m.memory_id} m={m} onOpen={onOpen} />
              ))}
            </ul>
          )}
        </div>
      )}
    </section>
  );
}

function MemoryPage() {
  const router = useRouter();
  const params = useSearchParams();
  const audit = useMemoryAudit();
  const [tab, setTab] = useState<Tab>("known");
  const open = params.get("open");
  const setOpen = (id: string | null) =>
    router.replace(id ? `/memory?open=${id}` : "/memory", { scroll: false });

  const events = audit.data?.episodic ?? [];

  return (
    <Page
      title="Memory"
      note={NOTES.memory}
      intro="Everything I know about you, and everything I remember. Change any of it, or make me forget it."
      actions={
        <Tabs
          label="Kind of memory"
          value={tab}
          onChange={setTab}
          items={[
            { value: "known", label: "What I know" },
            {
              value: "events",
              label: "Things that happened",
              count: events.length,
            },
          ]}
        />
      }
    >
      {tab === "known" ? (
        <Known />
      ) : (
        <>
          <Ask onOpen={setOpen} />
          {audit.isLoading ? (
            <Skeleton lines={4} />
          ) : audit.isError ? (
            <Trouble
              what="My memory couldn’t be read just now."
              onRetry={() => audit.refetch()}
            />
          ) : events.length === 0 ? (
            <Empty kind="memoryEvents" />
          ) : (
            <ul className="flex max-w-3xl flex-col">
              {events.map((m) => (
                <Entry key={m.memory_id} m={m} onOpen={setOpen} />
              ))}
            </ul>
          )}
        </>
      )}
      <Integrity />
      <MemorySheet id={open} onClose={() => setOpen(null)} />
    </Page>
  );
}

export default function Memory() {
  return (
    <Suspense fallback={null}>
      <MemoryPage />
    </Suspense>
  );
}
