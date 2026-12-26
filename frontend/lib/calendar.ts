export type CalendarDay = { date: string; count: number; dow: number };

const two = (n: number) => String(n).padStart(2, "0");

/** Every day of a month, keyed the way the backend keys them: by the day where you are. */
export function buildDays(year: number, month: number, counts: Record<string, number>): CalendarDay[] {
  const length = new Date(year, month + 1, 0).getDate();
  return Array.from({ length }, (_, i) => {
    const date = `${year}-${two(month + 1)}-${two(i + 1)}`;
    return { date, count: counts[date] ?? 0, dow: new Date(year, month, i + 1).getDay() };
  });
}

/** From the first midnight to the last moment of these days, where you are. In India a UTC day starts at half past five. */
function between(from: Date, through: Date): { start: string; end: string } {
  return { start: from.toISOString(), end: new Date(through.getTime() - 1).toISOString() };
}

export const monthRange = (year: number, month: number) => between(new Date(year, month, 1), new Date(year, month + 1, 1));

export function dayRange(date: string): { start: string; end: string } {
  const [year, month, day] = date.split("-").map(Number);
  return between(new Date(year, month - 1, day), new Date(year, month - 1, day + 1));
}

/** Columns to skip before day 1 in a Monday-first week grid. */
export function mondayOffset(dow: number): number {
  return (dow + 6) % 7;
}

/**
 * A day's tone on the quilt: an empty day is the sunk tone; busier days deepen toward the accent.
 * The text colour flips once the fill is dark enough to need it.
 */
export function quiltTone(
  count: number,
  max: number,
): { background: string; color: string } {
  if (count <= 0 || max <= 0)
    return { background: "var(--sunk)", color: "var(--mute)" };
  const ratio = Math.min(1, count / max);
  const pct = Math.round(22 + ratio * 78);
  return {
    background: `color-mix(in srgb, var(--accent) ${pct}%, var(--sunk))`,
    color: pct >= 58 ? "var(--accent-ink)" : "var(--ink)",
  };
}
