"use client";

import Link from "next/link";
import { NOTES } from "@/lib/voice";
import { ArrowRight } from "lucide-react";
import { Page } from "@/components/ui/Page";
import { Avatar } from "@/components/ui/Bits";
import { Empty, Skeleton, Trouble } from "@/components/ui/States";
import { useToYou } from "@/lib/hooks/useToYou";
import { usePeople } from "@/lib/hooks/usePeople";
import { feeling, howMuch, whoTheyAre } from "@/lib/people";
import { relativeTime } from "@/lib/time";

/** The people in your life, as Nova has come to know them from what you've said. */
export default function People() {
  const q = usePeople();
  const toYou = useToYou();
  const people = [...(q.data ?? [])].sort(
    (a, b) => b.mention_count - a.mention_count,
  );
  return (
    <Page
      title="People"
      note={NOTES.people}
      intro="I learn who matters to you from how you talk about them. Never from your contacts, and never from your messages with anyone else."
    >
      {q.isLoading ? (
        <Skeleton lines={4} />
      ) : q.isError ? (
        <Trouble
          what="Your people couldn’t be loaded just now."
          onRetry={() => q.refetch()}
        />
      ) : people.length === 0 ? (
        <Empty kind="people" />
      ) : (
        <ul className="flex flex-col">
          {people.map((p) => (
            <li key={p.person_id} className="rule-top">
              <Link
                href={`/people/${p.person_id}`}
                className="group grid grid-cols-[auto_1fr_auto] items-center gap-5 px-4 py-5 transition-colors hover:bg-surface"
              >
                <Avatar name={p.display_name} size={60} />
                <span className="min-w-0">
                  <span className="block font-display text-[length:var(--text-title)] leading-tight">
                    {p.display_name}
                  </span>
                  <span className="block text-ink-soft">
                    {whoTheyAre(p)} ·{" "}
                    {howMuch(
                      p.mention_count,
                      p.last_mentioned && relativeTime(p.last_mentioned),
                    )}
                  </span>
                  {p.notes.length > 0 && (
                    <span className="mt-1 block">{toYou(p.notes.at(-1) ?? "")}</span>
                  )}
                  {feeling(p) && (
                    <span className="mt-1 block text-ink-soft">{feeling(p)}</span>
                  )}
                  {(p.is_support_source || p.active_conflict) && (
                    <span className="mt-1 block text-[length:var(--text-small)] text-accent">
                      {p.is_support_source ? "Someone who supports you. " : ""}
                      {p.active_conflict
                        ? "There’s something unresolved between you."
                        : ""}
                    </span>
                  )}
                </span>
                <ArrowRight
                  aria-hidden
                  className="text-ink-soft transition-transform group-hover:translate-x-1"
                />
              </Link>
            </li>
          ))}
        </ul>
      )}
    </Page>
  );
}
