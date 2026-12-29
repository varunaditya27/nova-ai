import type { RelationshipOut } from "@/lib/api/types";

export type Spectrum = {
  key: string;
  left: string;
  right: string;
  /** 0..1 position on the track. */
  at: number;
  /** A plain sentence about what Nova does with it. */
  sentence: string;
};

const clamp = (n: number) => Math.max(0, Math.min(1, n));

/** The four things Nova has learned about how you like to talk, each as a spectrum plus a sentence. */
export function spectrums(
  r: Pick<
    RelationshipOut,
    | "formality_preference"
    | "response_length_preference"
    | "question_tolerance"
    | "unsolicited_advice_tolerance"
  >,
): Spectrum[] {
  const f = clamp(r.formality_preference);
  const l = clamp(r.response_length_preference);
  const q = clamp(r.question_tolerance);
  const a = clamp(r.unsolicited_advice_tolerance);
  return [
    {
      key: "formality",
      left: "Casual",
      right: "Formal",
      at: f,
      sentence:
        f < 0.4
          ? "You write casually, so I keep it relaxed."
          : f > 0.6
            ? "You write formally, so I keep it measured."
            : "I match your in-between tone.",
    },
    {
      key: "length",
      left: "Short replies",
      right: "Detailed replies",
      at: l,
      sentence:
        l < 0.4
          ? "You like it brief, so I get to the point."
          : l > 0.6
            ? "You like depth, so I explain fully."
            : "I give replies of a middling length.",
    },
    {
      key: "questions",
      left: "Fewer questions",
      right: "Enjoys being asked",
      at: q,
      sentence:
        q < 0.4
          ? "I ask you fewer questions."
          : q > 0.6
            ? "You seem to enjoy being asked, so I ask more."
            : "I ask a moderate number of questions.",
    },
    {
      key: "advice",
      left: "Just listen",
      right: "Welcomes advice",
      at: a,
      sentence:
        a < 0.4
          ? "I hold back advice unless you ask for it."
          : a > 0.6
            ? "You welcome advice, so I offer it freely."
            : "I offer advice now and then.",
    },
  ];
}

/** A score in [0,1] as a few honest words. */
export function closeness(n: number): string {
  if (n < 0.2) return "Still early";
  if (n < 0.5) return "Growing";
  if (n < 0.75) return "Close";
  return "Very close";
}

/** How often they have told Nova something hard, as she would say it. */
export function openness(times: number): string {
  if (times <= 0) return "You haven’t told me anything hard yet. No hurry.";
  if (times === 1) return "You’ve told me something hard once. I remember it.";
  if (times < 10) return `You’ve told me something hard in ${times} of our conversations.`;
  return "You’ve trusted me with hard things many times over.";
}
