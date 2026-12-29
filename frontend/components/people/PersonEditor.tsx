"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { Button } from "@/components/ui/Button";
import { FIELD } from "@/components/ui/EditableLine";
import { ForgetConfirm } from "@/components/ui/ForgetConfirm";
import { Receipt } from "@/components/ui/Receipt";
import { useEditPerson, useForgetPerson } from "@/lib/hooks/usePeople";
import { useToast } from "@/lib/hooks/useToast";
import { RELATIONSHIPS } from "@/lib/people";
import type { PersonOut } from "@/lib/api/types";

/** Put right who someone is, or make Nova forget them. */
export function PersonEditor({ person }: { person: PersonOut }) {
  const router = useRouter();
  const edit = useEditPerson();
  const forget = useForgetPerson();
  const { toast } = useToast();
  const [doing, setDoing] = useState<null | "edit" | "forget">(null);
  const [name, setName] = useState(person.display_name);
  const [role, setRole] = useState(person.role ?? "");
  const [kind, setKind] = useState(person.relationship_type);
  const [receipt, setReceipt] = useState<string | null>(null);

  if (receipt) return <Receipt receipt={receipt} onDone={() => router.push("/people")} />;
  if (doing === "forget")
    return (
      <ForgetConfirm
        what={person.display_name}
        askAboutMessages
        busy={forget.isPending}
        onKeep={() => setDoing(null)}
        onForget={(andMessages) =>
          forget.mutate(
            { id: person.person_id, andMessages },
            {
              onSuccess: (r) => setReceipt(r.receipt),
              onError: () => toast("I couldn’t forget them", "Nothing was changed. Please try again."),
            },
          )
        }
      />
    );
  if (doing === "edit")
    return (
      <form
        className="flex max-w-xl flex-col gap-4"
        onSubmit={(e) => {
          e.preventDefault();
          edit.mutate(
            { id: person.person_id, patch: { display_name: name.trim(), role: role.trim(), relationship_type: kind } },
            {
              onSuccess: () => {
                toast("Corrected. Thank you.");
                setDoing(null);
              },
              onError: () => toast("That didn’t stick.", "Nothing was changed. Please try again."),
            },
          );
        }}
      >
        <label className="flex flex-col gap-1.5">
          Their name
          <input autoFocus value={name} maxLength={60} onChange={(e) => setName(e.target.value)} className={FIELD} />
        </label>
        <label className="flex flex-col gap-1.5">
          Who they are to you
          <input
            value={role}
            maxLength={40}
            onChange={(e) => setRole(e.target.value)}
            placeholder="sister, lab partner, landlord…"
            className={FIELD}
          />
        </label>
        <label className="flex flex-col gap-1.5">
          Which is closest?
          <select value={kind} onChange={(e) => setKind(e.target.value)} className={FIELD}>
            {RELATIONSHIPS.map(([value, label]) => (
              <option key={value} value={value}>
                {label}
              </option>
            ))}
          </select>
        </label>
        <div className="flex gap-3">
          <Button type="submit" disabled={!name.trim() || edit.isPending}>
            Keep
          </Button>
          <Button type="button" variant="quiet" onClick={() => setDoing(null)}>
            Never mind
          </Button>
        </div>
      </form>
    );
  return (
    <div className="flex flex-wrap gap-3">
      <Button variant="quiet" onClick={() => setDoing("edit")}>
        That’s not quite right
      </Button>
      <Button variant="quiet" onClick={() => setDoing("forget")}>
        Forget {person.display_name}
      </Button>
    </div>
  );
}
