"use client";

import { useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { useQueryClient } from "@tanstack/react-query";
import { Button } from "@/components/ui/Button";
import { FIELD } from "@/components/ui/EditableLine";
import { EXPORT_URL, importNova, wipeNova } from "@/lib/api/client";
import { ApiError } from "@/lib/api/types";
import { useToast } from "@/lib/hooks/useToast";

const PHRASE = "forget everything";

/** Take everything with you, bring it back, or have none of it exist. */
export function YourData() {
  const qc = useQueryClient();
  const router = useRouter();
  const { toast } = useToast();
  const file = useRef<HTMLInputElement>(null);
  const [busy, setBusy] = useState(false);
  const [wiping, setWiping] = useState(false);
  const [typed, setTyped] = useState("");

  const bringBack = async (chosen: File) => {
    setBusy(true);
    try {
      await importNova(chosen);
      await qc.invalidateQueries();
      toast("Everything’s back.", "I remember it all, right where we left off.");
    } catch (e) {
      const why = e instanceof ApiError ? e.status : 0;
      toast(
        why === 409 ? "We already have a conversation here." : "I couldn’t read that file.",
        why === 409
          ? "A copy can only be opened into an empty Nova. Erase everything first, below, if you’re sure."
          : "It needs to be a copy you downloaded from this page.",
      );
    } finally {
      setBusy(false);
    }
  };

  const wipe = async () => {
    setBusy(true);
    try {
      await wipeNova(typed);
      try {
        localStorage.clear();
      } catch {
        /* private mode */
      }
      qc.clear();
      router.replace("/welcome");
    } catch {
      toast("I couldn’t erase everything.", "Nothing was changed. Please try again.");
      setBusy(false);
    }
  };

  return (
    <section aria-labelledby="yours" className="mt-20">
      <h2 id="yours" className="rule-top mb-5 pt-4 text-[length:var(--text-title)]">
        It’s all yours
      </h2>
      <div className="grid gap-12 lg:grid-cols-3">
        <div>
          <h3 className="text-[length:var(--text-read)]">Take it with you</h3>
          <p className="mb-5 mt-2 text-ink-soft">
            One file with every message, memory, person and goal. It is not
            encrypted, so keep it somewhere private.
          </p>
          <a
            href={EXPORT_URL}
            download
            className="inline-flex min-h-12 items-center fold-sm bg-accent px-7 font-medium text-accent-ink"
          >
            Download a copy
          </a>
        </div>
        <div>
          <h3 className="text-[length:var(--text-read)]">Bring it back</h3>
          <p className="mb-5 mt-2 text-ink-soft">
            On a new computer, or after starting over, open a copy and I’ll pick
            up where we left off.
          </p>
          <input
            ref={file}
            type="file"
            accept="application/json,.json"
            className="sr-only"
            aria-label="A copy of Nova’s memory"
            tabIndex={-1}
            onChange={(e) => {
              const chosen = e.target.files?.[0];
              e.target.value = "";
              if (chosen) bringBack(chosen);
            }}
          />
          <Button variant="quiet" disabled={busy} onClick={() => file.current?.click()}>
            Open a copy
          </Button>
        </div>
        <div>
          <h3 className="text-[length:var(--text-read)]">Erase everything</h3>
          <p className="mb-5 mt-2 text-ink-soft">
            Every word, memory and record on this computer, for good. Download a
            copy first if there is any chance you’ll want it.
          </p>
          {!wiping ? (
            <Button variant="quiet" onClick={() => setWiping(true)}>
              Erase everything…
            </Button>
          ) : (
            <form
              className="tone-sunk flex flex-col gap-4 px-6 py-5"
              onSubmit={(e) => {
                e.preventDefault();
                wipe();
              }}
            >
              <label htmlFor="wipe">
                Type <strong>{PHRASE}</strong> to go ahead. This can’t be undone.
              </label>
              <input
                id="wipe"
                autoFocus
                autoComplete="off"
                value={typed}
                onChange={(e) => setTyped(e.target.value)}
                className={`${FIELD} bg-ground`}
              />
              <div className="flex flex-wrap gap-3">
                <Button
                  type="submit"
                  variant="danger"
                  disabled={busy || typed.trim().toLowerCase() !== PHRASE}
                >
                  {busy ? "Erasing…" : "Erase it all"}
                </Button>
                <Button
                  type="button"
                  variant="quiet"
                  onClick={() => {
                    setWiping(false);
                    setTyped("");
                  }}
                >
                  No, keep it
                </Button>
              </div>
            </form>
          )}
        </div>
      </div>
    </section>
  );
}
