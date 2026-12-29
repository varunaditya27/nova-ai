"use client";

import { Empty, Skeleton, Trouble } from "@/components/ui/States";
import { useChapters } from "@/lib/hooks/useLife";
import { longDate } from "@/lib/time";
import { useToYou } from "@/lib/hooks/useToYou";

/** The long view: stretches of your life between the things that changed it, newest first. */
export function LifeChapters() {
  const q = useChapters();
  const toYou = useToYou();
  if (q.isLoading) return <Skeleton lines={4} />;
  if (q.isError)
    return <Trouble what="Your chapters couldn’t be loaded just now." onRetry={() => q.refetch()} />;
  const chapters = q.data ?? [];
  if (chapters.length === 0) return <Empty kind="lifeChapters" />;
  return (
    <ol className="flex flex-col gap-16">
      {chapters.map((c, i) => (
        <li key={c.chapter_id} className="grid gap-3 md:grid-cols-[11rem_1fr] md:gap-8">
          <div>
            <p className="label text-ink-soft">Chapter {chapters.length - i}</p>
            <p className="mt-1 text-[length:var(--text-small)] text-mute">
              {c.is_current
                ? `Since ${longDate(c.start_date)}`
                : `${longDate(c.start_date)} to ${longDate(c.end_date)}`}
            </p>
            {c.is_current && (
              <p className="mt-1 text-[length:var(--text-small)] text-accent">Where you are now</p>
            )}
          </div>
          <article className="max-w-2xl">
            <h2 className="rule-top pt-4 text-[length:var(--text-title)]">{c.title}</h2>
            {c.theme && <p className="mt-2 text-ink-soft">{toYou(c.theme)}</p>}
            <p className="read mt-3 whitespace-pre-wrap">{c.narrative}</p>
            {c.moments.length > 0 && (
              <>
                <h3 className="mt-6 text-ink-soft">What I remember from it</h3>
                <ul className="mt-2 flex flex-col gap-1.5">
                  {c.moments.map((m) => (
                    <li key={`${m.date}${m.title}`} className="grid gap-x-6 sm:grid-cols-[9rem_1fr]">
                      <span className="text-[length:var(--text-small)] text-mute">{longDate(m.date)}</span>
                      <span>{toYou(m.title)}</span>
                    </li>
                  ))}
                </ul>
              </>
            )}
            {c.growth.length > 0 && (
              <>
                <h3 className="mt-6 text-ink-soft">What changed</h3>
                <ul className="mt-2 flex list-disc flex-col gap-1.5 pl-6">
                  {c.growth.map((g) => (
                    <li key={g}>{toYou(g)}</li>
                  ))}
                </ul>
              </>
            )}
          </article>
        </li>
      ))}
    </ol>
  );
}
