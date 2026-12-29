import type { PersonOut } from "@/lib/api/types";

/** How things feel between you and someone, in a sentence, never a score. Nothing when there is nothing to say yet. */
export function feeling(
  p: Pick<PersonOut, "relationship_valence" | "valence_trend">,
): string {
  const base =
    p.relationship_valence > 0.3
      ? "Things sound warm between you"
      : p.relationship_valence < -0.3
        ? "Things sound strained between you"
        : "";
  const lately = p.valence_trend > 0.1 ? "getting better" : p.valence_trend < -0.1 ? "getting harder lately" : "";
  if (!base) return lately && `Things are ${lately} between you.`;
  return lately ? `${base}, and ${lately}.` : `${base}.`;
}

const RELATIONSHIP: Record<string, string> = {
  family_immediate: "Close family",
  family_extended: "Extended family",
  romantic_partner: "Partner",
  close_friend: "Close friend",
  friend: "Friend",
  acquaintance: "Acquaintance",
  colleague: "Colleague",
  manager: "Manager",
  mentor: "Mentor",
  peer_academic: "Classmate",
  peer_professional: "Professional peer",
  authority_figure: "Someone in authority",
  rival: "Rival",
  ex: "Ex",
  online_friend: "Online friend",
  unknown: "Someone in your life",
};

/** "close_friend" → "Close friend". Anything unrecognised is tidied, never shown as a code. */
export function relationshipLabel(type: string): string {
  return RELATIONSHIP[type] ?? tidy(type);
}

/** Every kind, for a picker. */
export const RELATIONSHIPS = Object.entries(RELATIONSHIP);

/** "Your sister", when you have said so; else the kind of relationship. Amma is not "Your amma". */
export function whoTheyAre(p: Pick<PersonOut, "display_name" | "role" | "relationship_type">): string {
  return p.role && p.role.toLowerCase() !== p.display_name.toLowerCase()
    ? `Your ${p.role}`
    : relationshipLabel(p.relationship_type);
}

/** "mentioned once, 2 weeks ago" */
export function howMuch(count: number, last: string | null): string {
  const times = count === 1 ? "once" : count === 2 ? "twice" : `${count} times`;
  return `mentioned ${times}${last ? `, ${count === 1 ? "" : "last "}${last}` : ""}`;
}

const FREQUENCY: Record<string, string> = {
  daily: "You talk about them nearly every day.",
  weekly: "You mention them most weeks.",
  monthly: "You mention them now and then.",
  rarely: "They come up only rarely.",
  unknown: "",
};

/** One sentence on how often they come up, or nothing when Nova can't tell yet. */
export function howOften(frequency: string): string {
  return FREQUENCY[frequency.toLowerCase()] ?? "";
}

const EVENTS: Record<string, string> = {
  conflict_onset: "An argument began",
  conflict_resolution: "An argument was settled",
  reconnection: "You got back in touch",
  boundary_violation: "A boundary was crossed",
  support_received: "They supported you",
  support_withheld: "They weren’t there when you needed them",
  user_set_boundary: "You set a boundary",
  user_avoided_conflict: "You steered clear of a conflict",
};

export const EVENT_TYPES = Object.keys(EVENTS);

export function plainEvent(type: string): string {
  return EVENTS[type] ?? tidy(type);
}

function tidy(text: string): string {
  const spaced = text.replace(/_/g, " ");
  return spaced.charAt(0).toUpperCase() + spaced.slice(1);
}

export function patternSureness(confidence: number): string {
  if (confidence >= 0.8) return "I’ve seen this several times";
  if (confidence >= 0.5) return "I’ve noticed this a few times";
  return "I suspect this, but I’m not sure yet";
}
