/** Plain names for Nova's tools — the UI never shows `reminders.create`. */
const TOOL_NAMES: Record<string, string> = {
  reminders: "Reminder",
  notes: "Note",
};

export function toolName(tool: string): string {
  return TOOL_NAMES[tool] ?? tool.replace(/_/g, " ");
}

const OPERATIONS: Record<string, string> = {
  create: "added",
  complete: "ticked off",
  delete: "removed",
  clear: "cleared",
};

/** "Reminder · added": what Nova did, in a word. */
export function operationPhrase(operation: string): string {
  return OPERATIONS[operation] ?? operation.replace(/_/g, " ");
}

export function outcomeWords(outcome: string, undone: boolean): string {
  if (undone) return "Undone";
  if (outcome === "success" || outcome === "ok") return "Done";
  if (outcome === "failed" || outcome === "error") return "Didn’t work";
  return outcome.replace(/_/g, " ");
}
