import type { SafetyEvent } from "@/lib/api/types";

/** What Nova did at a logged moment of concern, said the way a friend would say it. */
export function describeCheckIn({ tier, kind }: Pick<SafetyEvent, "tier" | "kind">): string {
  if (tier === "tier_1" || tier === "tier_2") {
    if (kind === "hurt_by_others")
      return "You told me someone was hurting you. I set everything else aside and shared who can help, day or night.";
    if (kind === "hurting_others")
      return "You were very angry with someone. I asked you to put some distance between you, and stayed to listen.";
  }
  switch (tier) {
    case "tier_1":
      return "A very heavy moment. I set everything else aside, stayed with you, and shared where to find help right away.";
    case "tier_2":
      return "You were struggling. I checked in gently and shared ways to get support.";
    case "tier_3":
      return "Something you said was heavier than the rest of it. I asked you about it.";
    default:
      return "";
  }
}

/** Only the moments Nova actually acted on or watched — "none" is not an event. */
export function worthShowing(events: SafetyEvent[]): SafetyEvent[] {
  return events.filter((e) => describeCheckIn(e) !== "");
}

/** Real people to call in India (checked 2026-12-25). The same numbers Nova offers during a crisis:
 *  backend/layer11_safety/escalation_engine.py is the source. */
export const HELPLINES: {
  name: string;
  phone: string;
  tel: string;
  when: string;
}[] = [
  {
    name: "Tele-MANAS",
    phone: "14416",
    tel: "14416",
    when: "Free, day and night, in 20 languages",
  },
  {
    name: "Vandrevala Foundation",
    phone: "9999 666 555",
    tel: "+919999666555",
    when: "Call or WhatsApp, day and night",
  },
  {
    name: "iCall",
    phone: "9152987821",
    tel: "9152987821",
    when: "Monday to Saturday, in the daytime",
  },
  {
    name: "Women Helpline",
    phone: "181",
    tel: "181",
    when: "If someone is hurting you. Free, day and night",
  },
  {
    name: "Emergency services",
    phone: "112",
    tel: "112",
    when: "If you or someone is in immediate danger",
  },
];
