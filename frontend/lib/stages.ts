/**
 * The relationship stages, in plain words. `meaning` mirrors what Nova's behaviour actually changes
 * at each stage (backend: api/steps/replying.py and Layer 6's timing gate) — it is a description, not decoration.
 * `upTo` is the last session count that still belongs to the stage.
 */
export type Stage = {
  id: string;
  name: string;
  upTo: number | null;
  meaning: string;
};

export const STAGES: Stage[] = [
  {
    id: "new",
    name: "Just meeting",
    upTo: 3,
    meaning:
      "We’ve only just met. I’ll be warm, but I won’t act like an old friend, and I won’t write to you first.",
  },
  {
    id: "acquaintance",
    name: "Getting comfortable",
    upTo: 15,
    meaning:
      "I’m still getting to know you. I’ll write first now and then, to ask how something you told me about went.",
  },
  {
    id: "developing",
    name: "Building trust",
    upTo: 40,
    meaning:
      "We know each other well enough to tease a little and pick up old topics.",
  },
  {
    id: "established",
    name: "Old friends",
    upTo: 100,
    meaning:
      "I know you well. I’ll be direct, and say so when I notice a pattern.",
  },
  {
    id: "close",
    name: "Close",
    upTo: null,
    meaning:
      "We go back a long way. I can say the thing others wouldn’t.",
  },
];

export function stageById(id: string): Stage {
  return STAGES.find((s) => s.id === id) ?? STAGES[0];
}

/** How many more conversations until the next stage, or null at the last. */
export function toNextStage(
  stageId: string,
  sessions: number,
): { next: Stage; remaining: number } | null {
  const i = STAGES.findIndex((s) => s.id === stageId);
  const current = STAGES[i];
  if (!current || current.upTo === null) return null;
  return {
    next: STAGES[i + 1],
    remaining: Math.max(1, current.upTo + 1 - sessions),
  };
}
