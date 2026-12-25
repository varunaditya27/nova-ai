"use client";

import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Page } from "@/components/ui/Page";
import { Button } from "@/components/ui/Button";
import { Skeleton, Trouble } from "@/components/ui/States";
import { getJobs, runJob } from "@/lib/api/client";
import type { JobStatus } from "@/lib/api/types";
import { relativeTime } from "@/lib/time";
import { CHORES, howOften, outcome, type Chore } from "@/lib/upkeep";
import { NOTES } from "@/lib/voice";

function ChoreRow({ chore, status }: { chore: Chore; status?: JobStatus }) {
  const qc = useQueryClient();
  const run = useMutation({ mutationFn: () => runJob(chore.name), onSettled: () => qc.invalidateQueries() });
  return (
    <li className="rule-top grid gap-3 pt-5 sm:grid-cols-[1fr_auto] sm:items-start sm:gap-8">
      <div>
        <h2 className="text-[length:var(--text-read)]">{chore.title}</h2>
        <p className="mt-1 text-ink-soft">{chore.what}</p>
        <div aria-live="polite" className="mt-2">
          {run.isError ? (
            <p className="text-danger">That didn’t run. Nothing was changed, and you can try again.</p>
          ) : (
            status?.last_run && <p>{outcome(chore, status.last_result)}</p>
          )}
        </div>
        {status && (
          <p className="mt-1 text-[length:var(--text-small)] text-mute">
            {status.last_run ? `Last done ${relativeTime(status.last_run)}` : "Not done yet"} ·{" "}
            {howOften(status.every_minutes)}
          </p>
        )}
      </div>
      <Button
        variant="quiet"
        aria-label={`${chore.title}: do it now`}
        onClick={() => run.mutate()}
        disabled={run.isPending}
      >
        {run.isPending ? "On it…" : "Do it now"}
      </Button>
    </li>
  );
}

/** Upkeep: Nova's housekeeping. It runs itself; here you can see when, what came of it, and do any of it now. */
export default function Upkeep() {
  const q = useQuery({ queryKey: ["jobs"], queryFn: getJobs });
  return (
    <Page
      title="Upkeep"
      note={NOTES.upkeep}
      intro="I tidy my memory and think things over by myself while Nova is running, and catch up on what I missed when it wasn’t."
    >
      {q.isLoading ? (
        <Skeleton lines={5} />
      ) : q.isError ? (
        <Trouble what="My list of chores couldn’t be loaded just now." onRetry={() => q.refetch()} />
      ) : (
        <ul className="flex max-w-3xl flex-col gap-10">
          {CHORES.map((c) => (
            <ChoreRow key={c.name} chore={c} status={q.data?.find((j) => j.job === c.name)} />
          ))}
        </ul>
      )}
    </Page>
  );
}
