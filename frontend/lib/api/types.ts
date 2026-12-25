/*
 * API response types, transcribed from docs/API_REFERENCE.md. The backend is the source of truth;
 * when it changes, mirror it here. All requests go same-origin through /api/* (app/api/[...path]/route.ts).
 */

/** A memory Nova recalled while writing a reply — the one permitted ambient element. */
export type Echo = {
  memory_id: string | null;
  summary: string;
  when: string | null;
  created_at: string | null;
};

export type ConversationMode =
  | "casual"
  | "emotional_support"
  | "crisis"
  | "celebration"
  | "technical_discussion"
  | "goal_planning"
  | "social_coaching"
  | "life_review";

/** GET /home — the Digital Desk. */
export type HomeOut = {
  greeting: string;
  current_chapter: string | null;
  relationship_stage: string;
  last_interaction_at: string | null;
  weather: string;
  active_goals: number;
  top_proactive: string | null;
  cold_start_active: boolean;
  message_count: number;
  name: string | null;
};

/** One persisted turn-half. GET /messages, /messages/search, bookmark/milestone mutations. */
export type MessageOut = {
  message_id: string;
  cursor: number;
  role: "user" | "nova";
  content: string;
  created_at: string | null;
  session_key: string;
  conversation_mode: ConversationMode | null;
  crisis_active: boolean;
  tool_invoked: boolean;
  echoes: Echo[];
  bookmarked: boolean;
  bookmark_category: string | null;
  is_milestone: boolean;
  milestone_label: string | null;
  /** Nova wrote this without being asked. */
  from_nova_first: boolean;
  /** You asked her to forget it; the words are gone. */
  redacted: boolean;
};

/** GET /memory/search — semantic episodic hits. */
export type MemoryOut = {
  memory_id: string;
  summary: string;
  importance: number;
  created_at: string | null;
  topic_tags: string[];
  kept_for_good: boolean;
  faded: boolean;
  forget_on: string | null;
};

/** POST /chat — the non-streamed full turn (also the streaming fallback). */
export type ChatResponse = {
  response: string;
  message_id: string | null;
  conversation_mode: ConversationMode;
  crisis_active: boolean;
  crisis_tier: string | null;
  tool_invoked: boolean;
  echoes: Echo[];
  session_id: string;
};

/** POST /chat/stream — the `meta` frame payload. */
export type ChatMeta = {
  session_id: string;
  message_id: string | null;
  conversation_mode: ConversationMode;
  crisis_active: boolean;
};

/** POST /chat/stream — a `token` frame payload. Concatenated tokens == the delivered text. */
export type ChatTokenFrame = { token: string; delay_ms: number };

/** POST /chat/stream — the `done` frame payload (carries the final echoes). */
export type ChatDone = ChatMeta & { tool_invoked: boolean; echoes: Echo[] };

/** GET /longitudinal/summaries, /longitudinal/latest — a week's chapter (Layer 10). */
export type LongitudinalSummary = {
  summary_id: string;
  week_start_date: string | null;
  week_end_date: string | null;
  session_count: number;
  dominant_theme: string;
  week_narrative: string;
};

/** GET /longitudinal/chapters — a stretch of your life, between two things that changed it. */
export type LifeChapter = {
  chapter_id: string;
  title: string;
  start_date: string;
  end_date: string | null;
  is_current: boolean;
  narrative: string;
  growth: string[];
};

/** GET /longitudinal/lookbacks — an anniversary, a milestone, or a whole year. */
export type LookBack = {
  packet_id: string;
  kind: string;
  headline: string;
  narrative: string;
  questions: string[];
  reference_date: string | null;
};

/** GET /calendar — per-day message counts for a heatmap. */
export type CalendarOut = {
  start: string;
  end: string;
  days: Record<string, number>;
};

/** GET /museum — "firsts" derived from the log + milestones + goals. */
export type MuseumEntry = {
  label: string;
  content: string;
  when: string | null;
};
export type MuseumOut = { entries: MuseumEntry[] };

/** GET/POST /goals (Layer 7). */
export type Goal = {
  goal_id: string;
  title: string;
  status: string;
  progress_score: number;
  description: string;
  deadline: string | null;
  deadline_description: string | null;
  milestones: {
    milestone_id: string;
    title: string;
    target_date: string | null;
    status: string;
  }[];
  habits: {
    title: string;
    frequency: string;
    current_streak: number;
    best_streak: number;
    total_check_ins: number;
  }[];
};

/** GET /relationship (Layer 4/5) — stage + learned communication-style calibration. */
export type RelationshipOut = {
  stage: string;
  total_sessions: number;
  total_messages_exchanged: number;
  tie_strength: number;
  vulnerability_moments: number;
  formality_preference: number;
  response_length_preference: number;
  question_tolerance: number;
  unsolicited_advice_tolerance: number;
};

/** GET /people (Layer 5) — a person in Nova's social graph. */
export type PersonOut = {
  person_id: string;
  display_name: string;
  relationship_type: string;
  /** The word you used: "sister", "lab partner". */
  role: string | null;
  /** What you have said about them. */
  notes: string[];
  relationship_valence: number;
  valence_trend: number;
  interaction_frequency: string;
  is_support_source: boolean;
  active_conflict: boolean;
  mention_count: number;
  last_mentioned: string | null;
};

export type SocialEvent = {
  event_id: string;
  event_type: string;
  summary: string;
  event_valence: number;
  event_timestamp: string | null;
  is_resolved: boolean;
};

export type SocialPattern = {
  pattern_id: string;
  pattern_type: string;
  plain_language_description: string;
  pattern_confidence: number;
  is_active: boolean;
};

/** GET /people/{id} — one person's full record + timeline. */
export type PersonDetailOut = PersonOut & {
  recent_events: SocialEvent[];
  active_patterns: SocialPattern[];
};

/** GET /proactive, and each `message` event of GET /proactive/stream: something Nova wrote first. */
export type NovaFirst = {
  item_id: string;
  item_type: string;
  message: string;
  message_id: string;
  sent_at: string | null;
};

/** GET /memory/audit (Layer 2). */
export type SemanticMemory = {
  memory_id: string;
  statement: string;
  confidence: number;
  learned_at: string | null;
  times_confirmed: number;
  /** What used to be so, latest first. */
  earlier: EarlierFact[];
};
export type EarlierFact = { statement: string; until: string };
export type EndedFact = EarlierFact & { memory_id: string };
export type Belief = {
  statement: string;
  used_to_think: string | null;
  changed_at: string | null;
};
export type MemoryAuditOut = {
  episodic: MemoryOut[];
  semantic: SemanticMemory[];
};

/** GET /memory/integrity — both tamper-evident hash chains. */
export type IntegrityOut = {
  status: "INTACT" | "TAMPER_DETECTED";
  audit_chain_ok: boolean;
  privacy_chain_ok: boolean;
  safety_chain_ok: boolean;
};

/** GET /knowledge — everything Nova holds as things she simply knows. */
export type Knowledge = {
  name: string | null;
  facts: SemanticMemory[];
  ongoing: { situation_id: string; description: string; stressful: boolean; started_at: string | null }[];
  helps: string[];
  upsets: { trigger_id: string; description: string }[];
  used_to_be: EndedFact[];
  nova_believes: Belief[];
};

/** Every forgetting answers with a signed receipt. It proves something went without saying what. */
export type Forgotten = { receipt: string };

/** POST /memory/receipt. */
export type ReceiptCheck = { genuine: boolean; kind: string | null; places: number; at: string | null };

/** GET/PUT /settings. */
export type Settings = {
  outreach_enabled: boolean;
  outreach_quiet_until: string | null;
  timezone: string;
};

/** GET /tools/records/{reminders|notes}. */
export type ToolRecord = { record_id: string; kind: string; text: string; due_at: string | null };

/** GET /admin/jobs. */
export type JobStatus = {
  job: string;
  every_minutes: number;
  last_run: string | null;
  last_result: Record<string, unknown>;
};

/** GET /sync/status (Layer 12 zero-knowledge relay). */
export type SyncStatus = {
  total_deltas: number;
  by_device: Record<string, number>;
  latest_cursor: number;
};

/** POST /admin/jobs/{name} — run a background job on demand. */
export type JobRunOut = { job: string; result: Record<string, unknown> };

/** GET /tools/pending (Layer 8) — a SOFT/HARD action awaiting confirmation. */
export type ToolConfirmation = {
  request_id: string;
  tool_name: string;
  action_type: string;
  action_description: string;
  tier: string;
  reversible: boolean;
};

/** POST /tools/confirm/{id} — the executed action's outcome. */
export type ToolResult = {
  ok: boolean;
  tool_name: string;
  operation: string;
  outcome: string;
  result_summary: string;
  error_message: string | null;
};

/** GET /tools/history — durable audit of executed actions. */
export type ToolAction = {
  action_id: string;
  tool_name: string;
  operation: string;
  action_type: string;
  outcome: string;
  result_summary: string;
  undone: boolean;
};

/** GET /safety/events (Layer 11) — a logged moment of concern. */
export type SafetyEvent = {
  tier: string;
  confidence: number;
  detected_at: string | null;
  signal_types: string[];
};

/** GET /onboarding (Layer 13). */
export type OnboardingOut = {
  cold_start_active: boolean;
  session_index: number;
};

/** GET /sessions, newest first. */
export type SessionOut = {
  session_key: string;
  turn_count: number;
  began_at: string | null;
  ended_at: string | null;
  /** Nova's note of what it was about; empty until it is over. */
  note: string;
  first_message_id: string | null;
};

/** POST /voice/transcribe — a dictated utterance transcribed locally. */
export type TranscribeOut = {
  transcript: string;
  confidence: number;
  language: string | null;
};

/** A thrown API error carrying the HTTP status and backend `detail`. */
export class ApiError extends Error {
  constructor(
    public status: number,
    public detail: string,
  ) {
    super(detail);
    this.name = "ApiError";
  }
}

/** GET /health/ready */
export interface Ready {
  status: "ready" | "not_ready";
  missing?: "database" | "ollama" | "model" | null;
  model?: string | null;
}
