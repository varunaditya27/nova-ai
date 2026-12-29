const STATUS: Record<string, string> = {
  active: "In progress",
  on_track: "On track",
  at_risk: "Slipping, and could use some attention",
  completed: "Done",
  abandoned: "Set aside",
  paused: "Paused",
};

export function statusWords(status: string): string {
  return STATUS[status] ?? status.replace(/_/g, " ");
}

export const isFinished = (status: string) => status === "completed";

const EVERY: Record<string, string> = {
  daily: "every day",
  weekly: "every week",
};

const TIMES = ["", "", "twice", "three times", "four times", "five times", "six times"];

/** "every week", "three times a week". */
export function habitCadence(frequency: string, times = 1): string {
  if (times > 1) return `${TIMES[times] ?? `${times} times`} a ${frequency === "daily" ? "day" : "week"}`;
  return EVERY[frequency] ?? frequency.replace(/_/g, " ");
}

/** "5 days in a row" / "3 weeks in a row" — streaks count in the habit's own unit. */
export function streakWords(streak: number, frequency: string): string {
  if (streak <= 0) return "Not started. Tell me when you do it";
  const unit = frequency === "weekly" ? "week" : "day";
  return `${streak} ${unit}${streak === 1 ? "" : "s"} in a row`;
}
