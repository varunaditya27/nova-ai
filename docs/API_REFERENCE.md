# Nova AI — API reference

Every endpoint of the backend and what it sends and returns. The running app has the same at `/docs` and `/openapi.json`;
`tests/unit/test_docs.py` fails when a route is missing here.

- **Address:** `http://127.0.0.1:8000` in development, `http://127.0.0.1:8090` in Docker. The web app reaches it through its own
  `/api/*`.
- **No sign-in.** One user, one computer. Requests that change anything are refused when they come from another site's page, or
  under a host name that is not in `api.allowed_hosts`.
- **Errors** are `{"detail": "…"}`: `403` not one of Nova's pages, `404` not there, `409` not possible now, `422` not understood,
  `503` something Nova needs is not running.
- **Times** are ISO 8601 with their zone. Days (`YYYY-MM-DD`) are the user's own.

## Streaming a reply

`POST /chat/stream` answers with server-sent events. `: waiting` comments arrive while Nova thinks.

| Event | Data |
|---|---|
| `meta` | `session_id`, `message_id`, `conversation_mode`, `crisis_active` |
| `token` | `token` and `delay_ms`: how long to wait before showing it. Joined, the tokens are the reply exactly |
| `done` | The same, with `tool_invoked` and `echoes` |
| `error` | Nova could not answer. Nothing was stored |

Send a `client_message_id` with every message. If the stream breaks, send the same message again with the same id: Nova answers
with the reply she already wrote, not a second one.

## The conversation

| Endpoint | Does | Query | Sends | Returns |
|---|---|---|---|---|
| `POST /chat` | One turn; returns the finished reply. |  | [ChatRequest](#chatrequest) | [ChatResponse](#chatresponse) |
| `POST /chat/stream` | The same turn as server-sent events. See below. |  | [ChatRequest](#chatrequest) |  |
| `GET /messages` | The conversation, newest first. Page back with `before`. | `limit`, `before` |  | list of [MessageOut](#messageout) |
| `GET /messages/search` | Exact words, with an optional date range. | `q`, `start`, `end`, `limit` |  | list of [MessageOut](#messageout) |
| `POST /messages/{message_id}/bookmark` | Save it, with an optional category. |  | [BookmarkIn](#bookmarkin) | [MessageOut](#messageout) |
| `DELETE /messages/{message_id}/bookmark` | Unsave it. |  |  | [MessageOut](#messageout) |
| `GET /bookmarks` | Saved messages. | `category` |  | list of [MessageOut](#messageout) |
| `POST /messages/{message_id}/milestone` | Mark a moment that mattered. |  | [MilestoneIn](#milestonein) | [MessageOut](#messageout) |
| `DELETE /messages/{message_id}/milestone` | Unmark it. |  |  | [MessageOut](#messageout) |
| `DELETE /messages/{message_id}` | Forget one exchange and everything Nova took from it. |  |  | [ForgottenOut](#forgottenout) |
| `GET /milestones` | Moments that mattered. |  |  | list of [MessageOut](#messageout) |

## Today, days and firsts

| Endpoint | Does | Query | Sends | Returns |
|---|---|---|---|---|
| `GET /home` | The Today page. |  |  | [HomeOut](#homeout) |
| `GET /calendar` | Messages per local day. | `start`, `end` |  | [CalendarOut](#calendarout) |
| `GET /museum` | The firsts. |  |  | [MuseumOut](#museumout) |

## What Nova knows

| Endpoint | Does | Query | Sends | Returns |
|---|---|---|---|---|
| `GET /memory/audit` | Every moment and fact, with why it is kept. |  |  | [MemoryAuditOut](#memoryauditout) |
| `GET /memory/integrity` | Whether the three chains are intact. |  |  | [IntegrityOut](#integrityout) |
| `GET /memory/search` | By meaning, or by words if the model is away. | `q`, `limit` |  | list of [MemoryOut](#memoryout) |
| `POST /memory/receipt` | Check a receipt. |  | [ReceiptIn](#receiptin) | [ReceiptOut](#receiptout) |
| `GET /memory/{memory_id}` | One moment. |  |  | [MemoryOut](#memoryout) |
| `DELETE /memory/{memory_id}` | Forget it; `and_messages=false` keeps the messages. | `and_messages` |  | [ForgottenOut](#forgottenout) |
| `POST /memory/{memory_id}/correct` | Reword it, keep it for good, or let it fade. |  | [MemoryCorrectionIn](#memorycorrectionin) | [MemoryOut](#memoryout) |
| `GET /knowledge` | Everything Nova knows: name, facts, what is going on, what helps and upsets. |  |  | [KnowledgeOut](#knowledgeout) |
| `PUT /knowledge/name` | What to call them. |  | [NameIn](#namein) |  |
| `POST /knowledge/facts` | Tell Nova something. |  | [FactIn](#factin) | [SemanticOut](#semanticout) |
| `PUT /knowledge/facts/{fact_id}` | Reword a fact. |  | [FactIn](#factin) |  |
| `DELETE /knowledge/facts/{fact_id}` | Forget a fact. | `and_messages` |  | [ForgottenOut](#forgottenout) |
| `POST /knowledge/ongoing/{situation_id}/over` | This has ended. |  |  |  |
| `DELETE /knowledge/ongoing/{situation_id}` | Forget it. |  |  | [ForgottenOut](#forgottenout) |
| `DELETE /knowledge/upsets/{trigger_id}` | This does not upset me. |  |  |  |
| `DELETE /knowledge/helps` | Clear what helps. |  |  |  |

## People

| Endpoint | Does | Query | Sends | Returns |
|---|---|---|---|---|
| `GET /people` | Everyone Nova knows of. |  |  | list of [PersonOut](#personout) |
| `GET /people/{person_id}` | One person: notes, events, patterns. |  |  | [PersonDetailOut](#persondetailout) |
| `PATCH /people/{person_id}` | Put it right. |  | [PersonEdit](#personedit) | [PersonOut](#personout) |
| `DELETE /people/{person_id}` | Forget them. | `and_messages` |  | [ForgottenOut](#forgottenout) |

## Goals

| Endpoint | Does | Query | Sends | Returns |
|---|---|---|---|---|
| `GET /goals` | Goals, by status if given. | `status` |  | list of [GoalOut](#goalout) |
| `POST /goals` | Add one. |  | [GoalCreate](#goalcreate) | [GoalOut](#goalout) |
| `GET /goals/{goal_id}` | One goal with its steps and habits. |  |  | [GoalOut](#goalout) |
| `PATCH /goals/{goal_id}` | Change its words, date or status. |  | [GoalUpdate](#goalupdate) | [GoalOut](#goalout) |
| `DELETE /goals/{goal_id}` | Remove it. |  |  |  |
| `POST /goals/{goal_id}/milestones/{milestone_id}/reached` | A step is done. |  |  | [GoalOut](#goalout) |

## Reminders and notes

| Endpoint | Does | Query | Sends | Returns |
|---|---|---|---|---|
| `GET /tools/records/{name}` | `reminders` or `notes` still open. |  |  | list of [ToolRecordOut](#toolrecordout) |
| `POST /tools/records/{name}` | Add one. |  | [ToolRecordIn](#toolrecordin) | [ToolResultOut](#toolresultout) |
| `POST /tools/records/{name}/{record_id}/{operation}` | `complete` or `delete` one. |  |  | [ToolResultOut](#toolresultout) |
| `GET /tools/pending` | Waiting for a yes. |  |  | list of [ToolConfirmationOut](#toolconfirmationout) |
| `POST /tools/confirm/{request_id}` | Yes. |  |  | [ToolResultOut](#toolresultout) |
| `POST /tools/deny/{request_id}` | No. |  |  |  |
| `POST /tools/undo/{action_id}` | Take it back. |  |  |  |
| `GET /tools/history` | What Nova did. |  |  | list of [ToolActionOut](#toolactionout) |

## The longer story

| Endpoint | Does | Query | Sends | Returns |
|---|---|---|---|---|
| `GET /longitudinal/summaries` | Weeks, newest first. | `limit` |  | list of [LongitudinalSummaryOut](#longitudinalsummaryout) |
| `GET /longitudinal/latest` | The last week written, or `null`. |  |  | [LongitudinalSummaryOut](#longitudinalsummaryout) |
| `GET /longitudinal/chapters` | Chapters, newest first. |  |  | list of [ChapterOut](#chapterout) |
| `GET /longitudinal/lookbacks` | Anniversaries, milestones and years. |  |  | list of [LookBackOut](#lookbackout) |

## When Nova writes first

| Endpoint | Does | Query | Sends | Returns |
|---|---|---|---|---|
| `GET /settings` | Whether and when Nova may write first. |  |  | [SettingsOut](#settingsout) |
| `PUT /settings` | Change it. |  | [SettingsIn](#settingsin) | [SettingsOut](#settingsout) |
| `GET /proactive` | What Nova wrote first and has not heard back about: at most one. |  |  | list of [ProactiveItemOut](#proactiveitemout) |
| `GET /proactive/stream` | Server-sent events: a message from Nova just arrived. |  |  |  |

## The two of you

| Endpoint | Does | Query | Sends | Returns |
|---|---|---|---|---|
| `GET /relationship` | How well they know each other, and how the user likes to talk. |  |  | [RelationshipOut](#relationshipout) |
| `GET /onboarding` | Whether they are still new to each other. |  |  | [OnboardingOut](#onboardingout) |
| `GET /sessions` | The sittings, newest first, with Nova's note of each. | `limit` |  | list of [SessionOut](#sessionout) |
| `PUT /sessions/{session_key}/note` | Put a note right. |  | [SittingNoteIn](#sittingnotein) | [SessionOut](#sessionout) |

## Their data as a whole

| Endpoint | Does | Query | Sends | Returns |
|---|---|---|---|---|
| `GET /export` | Everything, as one JSON file. |  |  |  |
| `POST /import` | Bring an export back, into an empty Nova only. |  | a file, as `file` | [ImportOut](#importout) |
| `POST /wipe` | Erase everything. `confirm` must be `forget everything`. |  | [WipeIn](#wipein) |  |

## Voice

| Endpoint | Does | Query | Sends | Returns |
|---|---|---|---|---|
| `POST /voice` | Read text aloud (`audio/mpeg`). `503` when Kokoro is off. |  | [VoiceRequest](#voicerequest) |  |
| `POST /voice/transcribe` | Speech to text. `503` when it is off. |  | a file, as `file` | [TranscribeOut](#transcribeout) |

## Safety

| Endpoint | Does | Query | Sends | Returns |
|---|---|---|---|---|
| `GET /safety/events` | Times the safety layer stepped in. | `limit` |  | list of [SafetyEventOut](#safetyeventout) |

## Sync

| Endpoint | Does | Query | Sends | Returns |
|---|---|---|---|---|
| `POST /sync/push` | Store an encrypted delta. |  | [SyncDeltaIn](#syncdeltain) | [SyncPushOut](#syncpushout) |
| `GET /sync/pull` | Deltas from other devices. | `device_id`, `after` |  | [SyncPullOut](#syncpullout) |
| `GET /sync/status` | What the relay holds. |  |  | [SyncStatusOut](#syncstatusout) |

## Machinery

| Endpoint | Does | Query | Sends | Returns |
|---|---|---|---|---|
| `GET /health` | The process is up. |  |  |  |
| `GET /health/ready` | Whether the database, the model and the vector store answer. `503` when Nova cannot talk. |  |  | [ReadyOut](#readyout) |
| `GET /admin/jobs` | Each background job and when it last ran. |  |  | list of [JobStatusOut](#jobstatusout) |
| `POST /admin/jobs/{name}` | Run one now. |  |  | [JobRunOut](#jobrunout) |

## Schemas

Fields marked * must be sent.

### BookmarkIn

| Field | Type |
|---|---|
| `category` | string or null |

### CalendarOut

| Field | Type |
|---|---|
| `start` | string or null |
| `end` | string or null |
| `days` | object |

### ChapterOut

| Field | Type |
|---|---|
| `chapter_id` | string |
| `title` | string |
| `start_date` | string |
| `end_date` | string or null |
| `is_current` | boolean |
| `narrative` | string |
| `growth` | list of string |

### ChatRequest

| Field | Type |
|---|---|
| `message`* | string |
| `session_id` | string or null |
| `client_message_id` | string or null |
| `user_typing_started_at` | date-time or null |
| `deletion_occurred` | boolean |
| `deletion_count` | integer |
| `peak_draft_length_chars` | integer |
| `final_draft_length_chars` | integer |
| `is_burst` | boolean |
| `burst_count` | integer |

### ChatResponse

| Field | Type |
|---|---|
| `response` | string |
| `message_id` | string or null |
| `conversation_mode` | string |
| `crisis_active` | boolean |
| `crisis_tier` | string or null |
| `tool_invoked` | boolean |
| `echoes` | list of [EchoOut](#echoout) |
| `session_id` | string |

### EchoOut

| Field | Type |
|---|---|
| `memory_id` | string or null |
| `summary` | string |
| `when` | string or null |
| `created_at` | string or null |

### FactIn

| Field | Type |
|---|---|
| `text`* | string |

### ForgottenOut

| Field | Type |
|---|---|
| `receipt` | string |

### GoalCreate

| Field | Type |
|---|---|
| `title`* | string |
| `description` | string |

### GoalOut

| Field | Type |
|---|---|
| `goal_id` | string |
| `title` | string |
| `status` | string |
| `progress_score` | number |
| `description` | string |
| `deadline` | string or null |
| `deadline_description` | string or null |
| `milestones` | list of [MilestoneOut](#milestoneout) |
| `habits` | list of [HabitOut](#habitout) |

### GoalUpdate

| Field | Type |
|---|---|
| `status` | string or null |
| `progress_score` | number or null |

### HabitOut

| Field | Type |
|---|---|
| `title` | string |
| `frequency` | string |
| `current_streak` | integer |
| `best_streak` | integer |
| `total_check_ins` | integer |

### HomeOut

| Field | Type |
|---|---|
| `greeting` | string |
| `current_chapter` | string or null |
| `relationship_stage` | string |
| `last_interaction_at` | string or null |
| `weather` | string |
| `active_goals` | integer |
| `top_proactive` | string or null |
| `cold_start_active` | boolean |
| `message_count` | integer |
| `name` | string or null |

### ImportOut

| Field | Type |
|---|---|
| `restored` | object |

### IntegrityOut

| Field | Type |
|---|---|
| `status` | string |
| `audit_chain_ok` | boolean |
| `privacy_chain_ok` | boolean |
| `safety_chain_ok` | boolean |

### JobRunOut

| Field | Type |
|---|---|
| `job` | string |
| `result` | object |

### JobStatusOut

| Field | Type |
|---|---|
| `job` | string |
| `every_minutes` | integer |
| `last_run` | string or null |
| `last_result` | object |

### KnowledgeOut

| Field | Type |
|---|---|
| `name` | string or null |
| `facts` | list of [SemanticOut](#semanticout) |
| `ongoing` | list of [SituationOut](#situationout) |
| `helps` | list of string |
| `upsets` | list of [SensitivityOut](#sensitivityout) |
| `nova_believes` | list of string |

### LongitudinalSummaryOut

| Field | Type |
|---|---|
| `summary_id` | string |
| `week_start_date` | string or null |
| `week_end_date` | string or null |
| `session_count` | integer |
| `dominant_theme` | string |
| `week_narrative` | string |

### LookBackOut

| Field | Type |
|---|---|
| `packet_id` | string |
| `kind` | string |
| `headline` | string |
| `narrative` | string |
| `questions` | list of string |
| `reference_date` | string or null |

### MemoryAuditOut

| Field | Type |
|---|---|
| `episodic` | list of [MemoryOut](#memoryout) |
| `semantic` | list of [SemanticOut](#semanticout) |

### MemoryCorrectionIn

| Field | Type |
|---|---|
| `correction_type`* | string |
| `new_content` | string or null |
| `expiry_date` | string or null |

### MemoryOut

| Field | Type |
|---|---|
| `memory_id` | string |
| `summary` | string |
| `importance` | number |
| `created_at` | string or null |
| `topic_tags` | list of string |
| `kept_for_good` | boolean |
| `faded` | boolean |
| `forget_on` | string or null |

### MessageOut

| Field | Type |
|---|---|
| `message_id` | string |
| `cursor` | integer |
| `role` | string |
| `content` | string |
| `created_at` | string or null |
| `session_key` | string |
| `conversation_mode` | string or null |
| `crisis_active` | boolean |
| `tool_invoked` | boolean |
| `echoes` | list of [EchoOut](#echoout) |
| `bookmarked` | boolean |
| `bookmark_category` | string or null |
| `is_milestone` | boolean |
| `milestone_label` | string or null |
| `from_nova_first` | boolean |
| `redacted` | boolean |

### MilestoneIn

| Field | Type |
|---|---|
| `label` | string or null |

### MilestoneOut

| Field | Type |
|---|---|
| `milestone_id` | string |
| `title` | string |
| `target_date` | string or null |
| `status` | string |

### MuseumEntryOut

| Field | Type |
|---|---|
| `label` | string |
| `content` | string |
| `when` | string or null |

### MuseumOut

| Field | Type |
|---|---|
| `entries` | list of [MuseumEntryOut](#museumentryout) |

### NameIn

| Field | Type |
|---|---|
| `name`* | string |

### OnboardingOut

| Field | Type |
|---|---|
| `cold_start_active` | boolean |
| `session_index` | integer |

### PersonDetailOut

| Field | Type |
|---|---|
| `person_id` | string |
| `display_name` | string |
| `relationship_type` | string |
| `role` | string or null |
| `notes` | list of string |
| `relationship_valence` | number |
| `valence_trend` | number |
| `interaction_frequency` | string |
| `is_support_source` | boolean |
| `active_conflict` | boolean |
| `mention_count` | integer |
| `last_mentioned` | string or null |
| `recent_events` | list of [SocialEventOut](#socialeventout) |
| `active_patterns` | list of [SocialPatternOut](#socialpatternout) |

### PersonEdit

| Field | Type |
|---|---|
| `display_name` | string or null |
| `relationship_type` | string or null |
| `role` | string or null |

### PersonOut

| Field | Type |
|---|---|
| `person_id` | string |
| `display_name` | string |
| `relationship_type` | string |
| `role` | string or null |
| `notes` | list of string |
| `relationship_valence` | number |
| `valence_trend` | number |
| `interaction_frequency` | string |
| `is_support_source` | boolean |
| `active_conflict` | boolean |
| `mention_count` | integer |
| `last_mentioned` | string or null |

### ProactiveItemOut

| Field | Type |
|---|---|
| `item_id` | string |
| `item_type` | string |
| `status` | string |
| `message` | string |
| `message_id` | string |
| `sent_at` | string or null |

### ReadyOut

| Field | Type |
|---|---|
| `status` | `ready` / `not_ready` |
| `missing` | `database` / `ollama` / `model` or null |
| `model` | string or null |

### ReceiptIn

| Field | Type |
|---|---|
| `receipt`* | string |

### ReceiptOut

| Field | Type |
|---|---|
| `genuine` | boolean |
| `kind` | string or null |
| `places` | integer |
| `at` | string or null |

### RelationshipOut

| Field | Type |
|---|---|
| `stage` | string |
| `total_sessions` | integer |
| `total_messages_exchanged` | integer |
| `tie_strength` | number |
| `trust_score` | number |
| `formality_preference` | number |
| `response_length_preference` | number |
| `question_tolerance` | number |
| `unsolicited_advice_tolerance` | number |

### SafetyEventOut

| Field | Type |
|---|---|
| `tier` | string |
| `confidence` | number |
| `detected_at` | string or null |
| `signal_types` | list of any |

### SemanticOut

| Field | Type |
|---|---|
| `memory_id` | string |
| `statement` | string |
| `confidence` | number |
| `learned_at` | string or null |
| `times_confirmed` | integer |

### SensitivityOut

| Field | Type |
|---|---|
| `trigger_id` | string |
| `description` | string |

### SessionOut

| Field | Type |
|---|---|
| `session_key` | string |
| `turn_count` | integer |
| `began_at` | string or null |
| `ended_at` | string or null |
| `note` | string |
| `first_message_id` | string or null |

### SettingsIn

| Field | Type |
|---|---|
| `outreach_enabled` | boolean or null |
| `quiet_days` | integer or null |

### SettingsOut

| Field | Type |
|---|---|
| `outreach_enabled` | boolean |
| `outreach_quiet_until` | string or null |
| `timezone` | string |

### SittingNoteIn

| Field | Type |
|---|---|
| `note`* | string |

### SituationOut

| Field | Type |
|---|---|
| `situation_id` | string |
| `description` | string |
| `stressful` | boolean |
| `started_at` | string or null |

### SocialEventOut

| Field | Type |
|---|---|
| `event_id` | string |
| `event_type` | string |
| `summary` | string |
| `event_valence` | number |
| `event_timestamp` | string or null |
| `is_resolved` | boolean |

### SocialPatternOut

| Field | Type |
|---|---|
| `pattern_id` | string |
| `pattern_type` | string |
| `plain_language_description` | string |
| `pattern_confidence` | number |
| `is_active` | boolean |

### SyncDeltaIn

| Field | Type |
|---|---|
| `delta_id`* | string |
| `source_device`* | string |
| `seq` | integer |
| `encrypted_payload`* | string |
| `size_bytes` | integer or null |

### SyncDeltaOut

| Field | Type |
|---|---|
| `cursor` | integer |
| `delta_id` | string |
| `source_device` | string |
| `seq` | integer |
| `encrypted_payload` | string |
| `size_bytes` | integer |

### SyncPullOut

| Field | Type |
|---|---|
| `deltas` | list of [SyncDeltaOut](#syncdeltaout) |
| `cursor` | integer |

### SyncPushOut

| Field | Type |
|---|---|
| `stored` | boolean |
| `delta_id` | string |

### SyncStatusOut

| Field | Type |
|---|---|
| `total_deltas` | integer |
| `by_device` | object |
| `latest_cursor` | integer |

### ToolActionOut

| Field | Type |
|---|---|
| `action_id` | string |
| `tool_name` | string |
| `operation` | string |
| `action_type` | string |
| `outcome` | string |
| `result_summary` | string |
| `undone` | boolean |

### ToolConfirmationOut

| Field | Type |
|---|---|
| `request_id` | string |
| `tool_name` | string |
| `action_type` | string |
| `action_description` | string |
| `tier` | string |
| `reversible` | boolean |

### ToolRecordIn

| Field | Type |
|---|---|
| `text`* | string |
| `due_at` | string or null |

### ToolRecordOut

| Field | Type |
|---|---|
| `record_id` | string |
| `kind` | string |
| `text` | string |
| `due_at` | string or null |

### ToolResultOut

| Field | Type |
|---|---|
| `ok` | boolean |
| `tool_name` | string |
| `operation` | string |
| `outcome` | string |
| `result_summary` | string |
| `error_message` | string or null |

### TranscribeOut

| Field | Type |
|---|---|
| `transcript` | string |
| `confidence` | number |
| `language` | string or null |

### VoiceRequest

| Field | Type |
|---|---|
| `text`* | string |
| `conversation_mode` | string |
| `voice_id` | string or null |

### WipeIn

| Field | Type |
|---|---|
| `confirm`* | string |
