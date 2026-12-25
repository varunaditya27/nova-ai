"use client";

import { useSyncExternalStore } from "react";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { Button } from "@/components/ui/Button";
import { Skeleton, Trouble } from "@/components/ui/States";
import { changeSettings, getSettings } from "@/lib/api/client";
import { useToast } from "@/lib/hooks/useToast";
import { longDate } from "@/lib/time";

const never = () => () => undefined;

/** "Asia/Kolkata" is where; "Kolkata time" is what anyone would say. */
const place = (zone: string) => `${(zone.split("/").pop() ?? zone).replace(/_/g, " ")} time`;

/** Whether Nova may write to you without being asked, and how it reaches you. */
export function WritingFirst() {
  const qc = useQueryClient();
  const { toast } = useToast();
  const q = useQuery({ queryKey: ["settings"], queryFn: getSettings });
  const change = useMutation({
    mutationFn: changeSettings,
    onSuccess: (s) => qc.setQueryData(["settings"], s),
    onError: () => toast("That didn’t stick.", "Nothing was changed. Please try again."),
  });
  const permission = useSyncExternalStore(
    never,
    () => ("Notification" in window ? Notification.permission : "unsupported"),
    () => "unsupported",
  );

  const askPermission = async () => {
    const answer = await Notification.requestPermission();
    toast(answer === "granted" ? "I’ll knock when I write." : "Understood. I’ll wait here instead.");
  };

  return (
    <section aria-labelledby="first" className="mt-20 max-w-3xl">
      <h2 id="first" className="rule-top mb-5 pt-4 text-[length:var(--text-title)]">
        When I write first
      </h2>
      <p className="read mb-6 text-ink-soft">
        Now and then I’ll ask how something went, or check in after a hard
        stretch. Never at night, never more than one a day, and less often if
        you don’t answer. Reminders you set always come.
        {q.data && ` My clock is set to ${place(q.data.timezone)}.`}
      </p>
      {q.isLoading ? (
        <Skeleton lines={2} />
      ) : q.isError || !q.data ? (
        <Trouble what="These settings couldn’t be loaded just now." onRetry={() => q.refetch()} />
      ) : (
        <div className="flex flex-col gap-5">
          <label className="flex min-h-11 cursor-pointer items-center gap-3">
            <input
              type="checkbox"
              checked={q.data.outreach_enabled}
              onChange={(e) => change.mutate({ outreach_enabled: e.target.checked })}
              className="size-5 accent-[var(--accent)]"
            />
            Let Nova write to me first
          </label>
          {q.data.outreach_enabled &&
            (q.data.outreach_quiet_until ? (
              <p>
                Staying quiet until {longDate(q.data.outreach_quiet_until)}.{" "}
                <Button variant="text" onClick={() => change.mutate({ quiet_days: 0 })}>
                  End it now
                </Button>
              </p>
            ) : (
              <p className="flex flex-wrap items-center gap-x-5 gap-y-2">
                Need some quiet?
                {[
                  [3, "Three days"],
                  [7, "A week"],
                  [30, "A month"],
                ].map(([days, label]) => (
                  <Button key={days} variant="text" onClick={() => change.mutate({ quiet_days: Number(days) })}>
                    {label}
                  </Button>
                ))}
              </p>
            ))}
          {permission === "default" && (
            <div>
              <Button variant="quiet" onClick={askPermission}>
                Show a notification when I write
              </Button>
              <p className="mt-2 text-[length:var(--text-small)] text-mute">
                Works while Nova is open in a tab. It never leaves this computer.
              </p>
            </div>
          )}
          {permission === "denied" && (
            <p className="text-[length:var(--text-small)] text-mute">
              Notifications are blocked for this site. You can allow them in your
              browser’s settings.
            </p>
          )}
        </div>
      )}
    </section>
  );
}
