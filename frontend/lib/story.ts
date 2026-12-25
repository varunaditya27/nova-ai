import type { LongitudinalSummary } from "@/lib/api/types";
import { toYou } from "@/lib/voice";

type Week = Pick<LongitudinalSummary, "compared" | "new_topics" | "goals_moved">;

const COMPARED: Record<string, string> = {
  lighter: "Lighter than the week before",
  heavier: "Heavier than the week before",
};

/** The small print of a week: how it compared, what moved, and what came up for the first time. */
export function besides(week: Week): string[] {
  return [
    COMPARED[week.compared],
    ...week.goals_moved.map(toYou),
    week.new_topics.length > 0 && `New in our conversations: ${week.new_topics.join(", ")}`,
  ].filter((line): line is string => Boolean(line));
}
