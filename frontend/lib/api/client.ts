/*
 * The typed API client. Every call is same-origin against /api/* (app/api/[...path]/route.ts).
 * JSON and blob endpoints live here; the two streams are read in useChatStream and useNovaFirst.
 */
import type { TypingSignals } from "@/lib/chat/typingSignals";
import {
  ApiError,
  type CalendarOut,
  type ChatResponse,
  type Goal,
  type HomeOut,
  type IntegrityOut,
  type JobRunOut,
  type JobStatus,
  type Knowledge,
  type LifeChapter,
  type LookBack,
  type Forgotten,
  type ReceiptCheck,
  type SemanticMemory,
  type Settings,
  type ToolRecord,
  type LongitudinalSummary,
  type MemoryAuditOut,
  type MemoryOut,
  type MessageOut,
  type MuseumOut,
  type PersonDetailOut,
  type PersonOut,
  type Ready,
  type NovaFirst,
  type RelationshipOut,
  type SafetyEvent,
  type SessionOut,
  type ToolAction,
  type ToolConfirmation,
  type ToolResult,
  type TranscribeOut,
} from "./types";

const BASE = "/api";

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${BASE}${path}`, init);
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const body = (await res.json()) as { detail?: string };
      if (body?.detail) detail = body.detail;
    } catch {
      /* non-JSON error body */
    }
    throw new ApiError(res.status, detail);
  }
  return (res.status === 204 ? undefined : await res.json()) as T;
}

const id = encodeURIComponent;

const json = (method: string, body: unknown): RequestInit => ({
  method,
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(body),
});

const jsonPost = (body: unknown): RequestInit => ({
  method: "POST",
  headers: { "Content-Type": "application/json" },
  body: JSON.stringify(body),
});

export function getHome(): Promise<HomeOut> {
  return requestJson<HomeOut>("/home");
}

export function getMessages(
  params: { limit?: number; before?: number } = {},
): Promise<MessageOut[]> {
  const q = new URLSearchParams();
  if (params.limit) q.set("limit", String(params.limit));
  if (params.before != null) q.set("before", String(params.before));
  const qs = q.toString();
  return requestJson<MessageOut[]>(`/messages${qs ? `?${qs}` : ""}`);
}

export function searchMessages(
  query: string,
  opts: { start?: string; end?: string; limit?: number } = {},
): Promise<MessageOut[]> {
  const q = new URLSearchParams({ q: query });
  if (opts.start) q.set("start", opts.start);
  if (opts.end) q.set("end", opts.end);
  if (opts.limit) q.set("limit", String(opts.limit));
  return requestJson<MessageOut[]>(`/messages/search?${q.toString()}`);
}

export function searchMemory(query: string, limit = 5): Promise<MemoryOut[]> {
  const q = new URLSearchParams({ q: query, limit: String(limit) });
  return requestJson<MemoryOut[]>(`/memory/search?${q.toString()}`);
}

export function getSummaries(limit = 10): Promise<LongitudinalSummary[]> {
  return requestJson<LongitudinalSummary[]>(
    `/longitudinal/summaries?limit=${limit}`,
  );
}

export function getCalendar(
  start?: string,
  end?: string,
): Promise<CalendarOut> {
  const q = new URLSearchParams();
  if (start) q.set("start", start);
  if (end) q.set("end", end);
  const qs = q.toString();
  return requestJson<CalendarOut>(`/calendar${qs ? `?${qs}` : ""}`);
}

export function getMuseum(): Promise<MuseumOut> {
  return requestJson<MuseumOut>("/museum");
}

export function getGoals(status?: string): Promise<Goal[]> {
  return requestJson<Goal[]>(
    `/goals${status ? `?status=${encodeURIComponent(status)}` : ""}`,
  );
}

export function getGoal(goalId: string): Promise<Goal> {
  return requestJson<Goal>(`/goals/${encodeURIComponent(goalId)}`);
}

export function createGoal(title: string, description?: string): Promise<Goal> {
  return requestJson<Goal>("/goals", jsonPost({ title, description }));
}

export function updateGoal(
  goalId: string,
  patch: { status?: string; progress_score?: number },
): Promise<Goal> {
  return requestJson<Goal>(`/goals/${encodeURIComponent(goalId)}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(patch),
  });
}

export async function deleteGoal(goalId: string): Promise<void> {
  const res = await fetch(`${BASE}/goals/${encodeURIComponent(goalId)}`, {
    method: "DELETE",
  });
  if (!res.ok)
    throw new ApiError(res.status, `goal delete failed (${res.status})`);
}

export function getRelationship(): Promise<RelationshipOut> {
  return requestJson<RelationshipOut>("/relationship");
}

export function getPeople(): Promise<PersonOut[]> {
  return requestJson<PersonOut[]>("/people");
}

export function getPerson(personId: string): Promise<PersonDetailOut> {
  return requestJson<PersonDetailOut>(
    `/people/${encodeURIComponent(personId)}`,
  );
}

/** What Nova wrote first and has not heard back about. */
export function getNovaFirst(): Promise<NovaFirst[]> {
  return requestJson<NovaFirst[]>("/proactive");
}

/** Forget one exchange and everything Nova took from it. */
export function forgetMessage(messageId: string): Promise<Forgotten> {
  return requestJson<Forgotten>(`/messages/${id(messageId)}`, { method: "DELETE" });
}

/** One memory in full — the detail view behind an echo or a list entry. */
export function getMemory(memoryId: string): Promise<MemoryOut> {
  return requestJson<MemoryOut>(`/memory/${encodeURIComponent(memoryId)}`);
}

/** Could Nova answer right now, and if not, what is missing? A 503 here is an answer, not an error. */
export async function getReady(): Promise<Ready> {
  return (await (await fetch(`${BASE}/health/ready`)).json()) as Ready;
}

export function getMemoryAudit(): Promise<MemoryAuditOut> {
  return requestJson<MemoryAuditOut>("/memory/audit");
}

export function getIntegrity(): Promise<IntegrityOut> {
  return requestJson<IntegrityOut>("/memory/integrity");
}

/** Forget a memory: the note, what was written from it and, if asked, the messages it came from. */
export function deleteMemory(memoryId: string, andMessages: boolean): Promise<Forgotten> {
  return requestJson<Forgotten>(`/memory/${id(memoryId)}?and_messages=${andMessages}`, { method: "DELETE" });
}

export function correctMemory(
  memoryId: string,
  correction: { correction_type: "edit" | "anchor" | "downgrade" | "expire"; new_content?: string; expiry_date?: string },
): Promise<MemoryOut> {
  return requestJson<MemoryOut>(`/memory/${id(memoryId)}/correct`, jsonPost(correction));
}

export function checkReceipt(receipt: string): Promise<ReceiptCheck> {
  return requestJson<ReceiptCheck>("/memory/receipt", jsonPost({ receipt }));
}

export function getKnowledge(): Promise<Knowledge> {
  return requestJson<Knowledge>("/knowledge");
}
export function setName(name: string): Promise<void> {
  return requestJson<void>("/knowledge/name", json("PUT", { name }));
}
export function addFact(text: string): Promise<SemanticMemory> {
  return requestJson<SemanticMemory>("/knowledge/facts", jsonPost({ text }));
}
export function editFact(factId: string, text: string): Promise<void> {
  return requestJson<void>(`/knowledge/facts/${id(factId)}`, json("PUT", { text }));
}
export function forgetFact(factId: string): Promise<Forgotten> {
  return requestJson<Forgotten>(`/knowledge/facts/${id(factId)}`, { method: "DELETE" });
}
export function endSituation(situationId: string): Promise<void> {
  return requestJson<void>(`/knowledge/ongoing/${id(situationId)}/over`, { method: "POST" });
}
export function forgetSituation(situationId: string): Promise<Forgotten> {
  return requestJson<Forgotten>(`/knowledge/ongoing/${id(situationId)}`, { method: "DELETE" });
}
export function forgetUpset(triggerId: string): Promise<void> {
  return requestJson<void>(`/knowledge/upsets/${id(triggerId)}`, { method: "DELETE" });
}
export function forgetHelps(): Promise<void> {
  return requestJson<void>("/knowledge/helps", { method: "DELETE" });
}

export function editPerson(
  personId: string,
  patch: { display_name?: string; role?: string; relationship_type?: string },
): Promise<PersonOut> {
  return requestJson<PersonOut>(`/people/${id(personId)}`, json("PATCH", patch));
}
export function forgetPerson(personId: string, andMessages: boolean): Promise<Forgotten> {
  return requestJson<Forgotten>(`/people/${id(personId)}?and_messages=${andMessages}`, { method: "DELETE" });
}

export function getChapters(): Promise<LifeChapter[]> {
  return requestJson<LifeChapter[]>("/longitudinal/chapters");
}
export function getLookBacks(): Promise<LookBack[]> {
  return requestJson<LookBack[]>("/longitudinal/lookbacks");
}

export function getSettings(): Promise<Settings> {
  return requestJson<Settings>("/settings");
}
export function changeSettings(change: { outreach_enabled?: boolean; quiet_days?: number }): Promise<Settings> {
  return requestJson<Settings>("/settings", json("PUT", change));
}

/** A plain link target: the browser downloads the whole of Nova's memory as one file. */
export const EXPORT_URL = `${BASE}/export`;

/** The same copy, readable only with the passphrase. */
export async function exportLocked(passphrase: string): Promise<Blob> {
  const answer = await fetch(`${BASE}/export`, jsonPost({ passphrase }));
  if (!answer.ok) throw new ApiError(answer.status, "the copy could not be made");
  return answer.blob();
}

export function importNova(file: File, passphrase = ""): Promise<{ restored: Record<string, number> }> {
  const form = new FormData();
  form.append("file", file);
  if (passphrase) form.append("passphrase", passphrase);
  return requestJson("/import", { method: "POST", body: form });
}

export function wipeNova(confirm: string): Promise<void> {
  return requestJson<void>("/wipe", jsonPost({ confirm }));
}

export function getToolRecords(kind: "reminders" | "notes"): Promise<ToolRecord[]> {
  return requestJson<ToolRecord[]>(`/tools/records/${kind}`);
}
export function addToolRecord(kind: "reminders" | "notes", text: string, dueAt?: string): Promise<ToolResult> {
  return requestJson<ToolResult>(`/tools/records/${kind}`, jsonPost({ text, due_at: dueAt }));
}
export function changeToolRecord(
  kind: "reminders" | "notes",
  recordId: string,
  operation: "complete" | "delete",
): Promise<ToolResult> {
  return requestJson<ToolResult>(`/tools/records/${kind}/${id(recordId)}/${operation}`, { method: "POST" });
}

export function reachMilestone(goalId: string, milestoneId: string): Promise<Goal> {
  return requestJson<Goal>(`/goals/${id(goalId)}/milestones/${id(milestoneId)}/reached`, { method: "POST" });
}

export function getJobs(): Promise<JobStatus[]> {
  return requestJson<JobStatus[]>("/admin/jobs");
}

export function runJob(name: string): Promise<JobRunOut> {
  return requestJson<JobRunOut>(`/admin/jobs/${encodeURIComponent(name)}`, {
    method: "POST",
  });
}

export function putSittingNote(key: string, note: string): Promise<SessionOut> {
  return requestJson<SessionOut>(`/sessions/${id(key)}/note`, {
    method: "PUT",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ note }),
  });
}

export function getSessions(): Promise<SessionOut[]> {
  return requestJson<SessionOut[]>("/sessions");
}

export function getPendingTools(): Promise<ToolConfirmation[]> {
  return requestJson<ToolConfirmation[]>("/tools/pending");
}

export function confirmTool(requestId: string): Promise<ToolResult> {
  return requestJson<ToolResult>(
    `/tools/confirm/${encodeURIComponent(requestId)}`,
    {
      method: "POST",
    },
  );
}

export function denyTool(requestId: string): Promise<{ denied: string }> {
  return requestJson<{ denied: string }>(
    `/tools/deny/${encodeURIComponent(requestId)}`,
    {
      method: "POST",
    },
  );
}

export function getToolHistory(): Promise<ToolAction[]> {
  return requestJson<ToolAction[]>("/tools/history");
}

export function undoTool(actionId: string): Promise<{ undone: boolean }> {
  return requestJson<{ undone: boolean }>(
    `/tools/undo/${encodeURIComponent(actionId)}`,
    {
      method: "POST",
    },
  );
}

export function getSafetyEvents(limit = 20): Promise<SafetyEvent[]> {
  return requestJson<SafetyEvent[]>(`/safety/events?limit=${limit}`);
}

export function getBookmarks(category?: string): Promise<MessageOut[]> {
  return requestJson<MessageOut[]>(
    `/bookmarks${category ? `?category=${encodeURIComponent(category)}` : ""}`,
  );
}

export function getMilestones(): Promise<MessageOut[]> {
  return requestJson<MessageOut[]>("/milestones");
}

export function setBookmark(
  messageId: string,
  category?: string,
): Promise<MessageOut> {
  return requestJson<MessageOut>(
    `/messages/${messageId}/bookmark`,
    jsonPost({ category }),
  );
}

export function removeBookmark(messageId: string): Promise<MessageOut> {
  return requestJson<MessageOut>(`/messages/${messageId}/bookmark`, {
    method: "DELETE",
  });
}

export function setMilestone(
  messageId: string,
  label?: string,
): Promise<MessageOut> {
  return requestJson<MessageOut>(
    `/messages/${messageId}/milestone`,
    jsonPost({ label }),
  );
}

export function removeMilestone(messageId: string): Promise<MessageOut> {
  return requestJson<MessageOut>(`/messages/${messageId}/milestone`, {
    method: "DELETE",
  });
}

/** One message on its way to Nova. `client_message_id` is made once per message, so sending it again
 *  after a dropped connection fetches the answer that was missed instead of starting a second turn. */
export type Outgoing = { message: string; client_message_id: string; session_id?: string } & Partial<TypingSignals>;

/** `crypto.randomUUID` exists only on https and localhost; this works on a home network too. */
export function messageId(): string {
  return Array.from(crypto.getRandomValues(new Uint8Array(16)), (b) => b.toString(16).padStart(2, "0")).join("");
}

export function postChat(outgoing: Outgoing): Promise<ChatResponse> {
  return requestJson<ChatResponse>("/chat", jsonPost(outgoing));
}

export const chatStreamRequest = (outgoing: Outgoing): RequestInit => jsonPost(outgoing);

/** Synthesize speech. Throws (any non-200, incl. 503) so the caller can quietly stay text. */
export async function postVoice(
  text: string,
  conversationMode = "casual",
  voiceId?: string,
): Promise<Blob> {
  const res = await fetch(
    `${BASE}/voice`,
    jsonPost({ text, conversation_mode: conversationMode, voice_id: voiceId }),
  );
  if (!res.ok)
    throw new ApiError(res.status, `voice unavailable (${res.status})`);
  return res.blob();
}

/** Upload a recorded utterance for transcription. Throws (any non-200, incl. 503) so the caller
 * can fall back to letting the user type instead. */
export async function transcribeVoice(blob: Blob): Promise<TranscribeOut> {
  const form = new FormData();
  form.append("file", blob, "clip.webm");
  const res = await fetch(`${BASE}/voice/transcribe`, {
    method: "POST",
    body: form,
  });
  if (!res.ok)
    throw new ApiError(res.status, `transcription unavailable (${res.status})`);
  return (await res.json()) as TranscribeOut;
}
