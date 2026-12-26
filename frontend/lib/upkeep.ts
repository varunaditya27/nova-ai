/** Nova's background housekeeping, in plain words. `name` is the backend job id (background/jobs.py). */
export type Chore = {
  name: string;
  title: string;
  what: string;
  /** What came of it, in a sentence. */
  tell: (result: Record<string, unknown>) => string;
};

const n = (v: unknown) => (typeof v === "number" ? v : 0);
const count = (v: unknown, one: string, many: string) => `${n(v)} ${n(v) === 1 ? one : many}`;
const sentence = (parts: (string | false)[], otherwise: string) => {
  const said = parts.filter(Boolean).join(", ");
  return said ? `${said.charAt(0).toUpperCase()}${said.slice(1)}.` : otherwise;
};

/** Why nothing was sent. The keys are the reasons Layer 6 gives (choosing.py). */
const HELD_BACK: Record<string, string> = {
  "nothing due": "Nothing worth bringing up right now.",
  "still getting to know each other": "Still getting to know you, so I’m staying quiet for now.",
  late_night_block: "Something is waiting, but not at this hour.",
  active_session: "We’re talking already.",
  daily_cap_reached: "I’ve written to you once today. That’s enough.",
  min_gap_not_met: "I wrote recently. I’ll give it a rest.",
  post_crisis_sensitivity: "Giving you some quiet after a hard moment.",
  relationship_too_new: "Too soon. We’ve only just met.",
  user_quiet_period: "You asked for quiet, so I’m keeping it.",
  turned_off: "You’ve asked me not to write first, so I won’t.",
  not_when_they_are_around: "Something is waiting for an hour when you’re usually around.",
  before_earliest_send_time: "Something is coming up, but not yet.",
  not_in_a_bad_stretch: "Nothing that can’t wait until things are lighter.",
  too_early_for_this: "I’d like to know you better before I bring this up.",
  nothing_good_to_say: "I had a thought, but nothing worth sending.",
  "could not find the right words": "I tried to write to you and didn’t like how it sounded.",
};

export const CHORES: Chore[] = [
  {
    name: "memory_consolidation",
    title: "Tidy memories",
    what: "I let small details fade, and when the same thing keeps coming up I write it down as something I know.",
    tell: (r) =>
      sentence(
        [
          n(r.faded) > 0 && `${count(r.faded, "small memory has", "small memories have")} faded`,
          n(r.expired) > 0 && `${count(r.expired, "memory", "memories")} let go, on the date you set`,
          n(r.tidied) > 0 && `${count(r.tidied, "note", "notes")} merged or put out of date`,
          n(r.patterns) > 0 && `${count(r.patterns, "thing", "things")} I now simply know`,
        ],
        "Everything was already in order.",
      ),
  },
  {
    name: "unread_messages",
    title: "Go back to what I missed",
    what: "If I answered you but was cut off before I could take it in, I read it again so nothing gets lost.",
    tell: (r) =>
      n(r.read) > 0 ? `Went back to ${count(n(r.read), "message", "messages")}.` : "I haven’t missed anything.",
  },
  {
    name: "sitting_notes",
    title: "Note our conversations",
    what: "When a conversation is over I write down what it was about, so the next one can pick up from there.",
    tell: (r) =>
      n(r.noted) > 0 ? `${count(n(r.noted), "conversation", "conversations")} written up.` : "Nothing new to write up.",
  },
  {
    name: "proactive_check",
    title: "Decide whether to write to you",
    what: "I work out whether there’s something worth bringing up, and whether now is a decent time.",
    tell: (r) =>
      n(r.sent) > 0
        ? "I wrote to you. It’s in our conversation."
        : (HELD_BACK[String(r.reason)] ?? "Something is waiting for a better moment."),
  },
  {
    name: "reminders",
    title: "Say your reminders",
    what: "I check whether anything you asked to be reminded about has come due.",
    tell: (r) => (n(r.said) > 0 ? `Said ${count(r.said, "reminder", "reminders")}.` : "Nothing due."),
  },
  {
    name: "longitudinal_summary",
    title: "Write up the week",
    what: "Once a week is over, I write a short account of it for Our story.",
    tell: (r) =>
      r.written
        ? "Last week is written up in Our story."
        : r.reason === "already written"
          ? "Last week is already written up."
          : "We didn’t talk last week, so there’s nothing to write.",
  },
  {
    name: "narrative_arc",
    title: "Write the chapter you’re in",
    what: "I go back over what has happened and write the current chapter of your life again.",
    tell: (r) =>
      n(r.chapters) > 0
        ? `Your story has ${count(r.chapters, "chapter", "chapters")} so far.`
        : "There’s nothing to write from yet.",
  },
  {
    name: "life_calendar",
    title: "Keep the anniversaries",
    what: "I keep track of milestones and anniversaries, and write a look-back when one comes round.",
    tell: (r) =>
      n(r.retrospectives) > 0
        ? `Wrote ${count(r.retrospectives, "look-back", "look-backs")}. See Our story.`
        : `Watching ${count(r.entries, "date", "dates")}. None are due.`,
  },
  {
    name: "distress_gap",
    title: "Notice when you go quiet",
    what: "If you left after a hard conversation and haven’t been back, I plan a gentle check-in.",
    tell: (r) => (r.queued ? "I’ll check in on you soon." : "No need right now."),
  },
  {
    name: "goal_staleness",
    title: "Look over your goals",
    what: "Goals nobody has mentioned in a long while quietly step aside. Mention one and it’s back.",
    tell: (r) =>
      sentence(
        [`Looked over ${count(r.scanned, "goal", "goals")}`, n(r.changed) > 0 && `${n(r.changed)} moved`],
        "No goals to look over.",
      ),
  },
  {
    name: "pattern_detection",
    title: "Spot patterns in your days",
    what: "I look for things that keep repeating: which days are hard, what comes before a good one.",
    tell: (r) =>
      n(r.patterns) > 0
        ? `I see ${count(r.patterns, "pattern", "patterns")}, ${n(r.new_patterns)} of them new.`
        : "Nothing clear enough to call a pattern.",
  },
  {
    name: "social_pattern_detection",
    title: "Spot patterns with your people",
    what: "I look for themes that repeat in your relationships.",
    tell: (r) =>
      n(r.patterns) > 0
        ? `I see ${count(r.patterns, "pattern", "patterns")}. Look under People.`
        : "Nothing clear enough to call a pattern.",
  },
  {
    name: "dependency_monitor",
    title: "Check the balance",
    what: "I make sure I’m a help in your life and not a stand-in for the people in it.",
    tell: (r) =>
      r.tier === "healthy"
        ? "All well."
        : `You may be leaning on me a lot${Array.isArray(r.signs) && r.signs.length ? ` (${r.signs.join(", ")})` : ""}. I’ll nudge you toward your people a little more.`,
  },
  {
    name: "index_rebuild",
    title: "Reshelve memories",
    what: "I make sure every memory can be found quickly.",
    tell: (r) =>
      r.connected === false
        ? "The fast index isn’t running, so finding memories takes a little longer. Nothing is missing."
        : n(r.indexed) > 0
          ? `Reshelved ${count(r.indexed, "memory", "memories")}.`
          : "Every memory is on its shelf.",
  },
  {
    name: "integrity_check",
    title: "Verify nothing was altered",
    what: "I check that my records haven’t been tampered with.",
    tell: (r) =>
      r.status === "INTACT"
        ? "Everything checks out: nothing was altered."
        : "Something doesn’t add up. Open Privacy to look closer.",
  },
];

/** The backend records `{error: true}` when a job failed on its own schedule. */
export function outcome(chore: Chore, result: Record<string, unknown>): string {
  return result.error ? "That didn’t work last time. I’ll try again within the hour." : chore.tell(result);
}

/** "every minute", "every 6 hours", "once a week". */
export function howOften(minutes: number): string {
  if (minutes >= 7 * 1440) return "once a week";
  if (minutes >= 1440) return "once a day";
  if (minutes >= 60) return minutes === 60 ? "every hour" : `every ${Math.round(minutes / 60)} hours`;
  return minutes === 1 ? "every minute" : `every ${minutes} minutes`;
}
