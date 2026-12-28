# Nova AI — Master architecture

The map of the whole system: what a conversation turn does, what each layer owns, the rules that hold everywhere, and
where data lives. Each layer has its own short page (`layer-N-architecture.md`). When code and a document disagree, **the code is right**.

---

## 1. What Nova is

Nova is a companion for one person, over a long time, on that person's own computer. Every decision serves one aim:
*being worth returning to over a long arc of someone's life.*

- **Continuity over cleverness.** Nova invests in keeping what matters and bringing it back at the right moment.
- **Emotion is an input, not a label.** It decides what is remembered, what is said, how long the reply is, and when to
  stay quiet.
- **Safety and privacy are structure.** Crisis handling waits for nothing. Forgetting is complete. The logs show tampering.

---

## 2. One turn

<p align="center"><img src="diagrams/turn.svg" alt="One conversation turn. A crisis scan reads the message before anything else, and Layer 3 reads it a second time; either can replace the reply. Otherwise the message is perceived, read, matched with memories and answered in one model call, then checked and delivered. Notes are taken after the reply and feed the next turn." width="100%"></p>

*Figure: from the message to the reply, and what is kept afterwards.*

`api/turns.py::take_turn` runs one turn at a time. `backend/pipeline/conversation_orchestrator.py` owns the order and
nothing else; each step is a function in `api/steps/`, bound to the running app.

1. **Crisis scan** (Layer 11): word patterns on the raw message. A plain crisis is answered at once.
2. **Wait for the last turn's notes**, so this one sees them.
3. **Perceive** (Layer 1): the time for the user, the silence before, how it was written, and what is unusual about that for them.
4. **Read** (Layer 3): one model call for emotion, intent and mode. It also gives the crisis question a second reading.
5. **Recall** (Layer 2): at most three moments, by what the message is about. If it looks back at a stretch of time, what is noted from it; if it
   asks Nova to remember, the user's own words too. Facts and the notes of the last three sittings are not recalled; they are always there. A note or a reminder comes back when they talk about it.
6. **Onboarding** (Layer 13): perhaps one question to weave in, while they are new.
7. **Errand** (Layer 8): if they asked for a reminder or a note, do it, and skip step 8.
8. **Write** (Layer 4): one model call, from one brief.
9. **Guardrails** (Layer 11), then **delivery** (Layer 9): layout, pacing.
10. **Record** the messages, the session and any crisis, before the reply is returned.
11. **Reflect**, behind the reply, on one worker (`api/post_turn.py`): the Keeper reads the turn once more, and goals,
    people, style and Nova's own beliefs are updated.

A turn is two model calls before the reply, and one or two after it.

**When things fail.** A failure before the reply raises `TurnFailed`: nothing is stored, and the app says so and keeps the
message ready to send again. A crisis is answered even if everything after its detection fails. A failure after the reply is
logged and never reaches the user.

---

## 3. The layers

| # | Layer | Owns | On the live path |
|---|---|---|---|
| 1 | [Input Perception](layer-1-architecture.md) | When and how a message came | `api/steps/listening.py` |
| 2 | [Memory](layer-2-architecture.md) | Facts, moments, what is going on, Nova's own beliefs; recall and forgetting over time | `api/steps/remembering.py`, `api/writers/keeping.py` |
| 3 | [Emotion & Reasoning](layer-3-architecture.md) | What the message means and which mode it calls for | `api/steps/listening.py` |
| 4 | [Persona & Generation](layer-4-architecture.md) | Who Nova is, and the reply | `api/steps/replying.py`, `noticing.py` |
| 5 | [Social Intelligence](layer-5-architecture.md) | The people in their life | `api/writers/people.py` |
| 6 | [Proactive Engagement](layer-6-architecture.md) | Whether and when Nova writes first | `api/outreach.py` |
| 7 | [Goals & Accountability](layer-7-architecture.md) | Goals, steps, habits | `api/writers/goals.py` |
| 8 | [Tools & Actions](layer-8-architecture.md) | Reminders and notes | `api/steps/tools.py` |
| 9 | [Output & Interaction](layer-9-architecture.md) | How a reply looks, arrives and sounds | `api/steps/delivering.py`, `api/streaming.py` |
| 10 | [Longitudinal Life](layer-10-architecture.md) | Weeks, chapters, patterns, look-backs | `background/` |
| 11 | [Safety & Crisis](layer-11-architecture.md) | Crisis detection and reply, guardrails, dependency | `api/steps/crisis.py`, `delivering.py` |
| 12 | [Privacy & Data](layer-12-architecture.md) | Forgetting, receipts, corrections, export (locked if they like) and wipe | `api/forgetting.py`, `api/traces.py` |
| 13 | [Onboarding & Cold Start](layer-13-architecture.md) | The first few conversations | `api/steps/onboarding.py` |

`backend/` holds the layers: standard library only, everything they need injected. `api/` connects them to the running
app. `infra/` is the only place that knows about Postgres, Chroma and Ollama.

---

## 4. Rules that hold everywhere

1. **Safety waits for nothing** and cannot be switched off by any other layer.
2. **Every reply passes the guardrails and Layer 9**, and so does every message Nova sends first. If the guardrails cannot run,
   nothing ships.
3. **The model never sees a timestamp or a score.** It sees "Friday evening" and "they are having a hard week".
4. **No invented memories.** When nothing came to mind, the brief says so. Asked about something nothing she holds mentions, she is told that, by name.
5. **Time is the user's.** `api/clock.py` is the only place a local day is worked out. Storage is UTC, and times leave the API
   with their zone.
6. **Memory changes only after the reply.**
7. **Every note names the message it came from.** A new kind of note that does not cannot be forgotten properly.
   Reminders, notes and everything written from a memory are included.
8. **The message log is the conversation.** History, sessions, moods and rhythm are read from it; nothing keeps a second copy.
9. **Nova writes first in the conversation itself**, at most once in a while, and never while they are new, in crisis, or have
   asked for quiet.
10. **Nothing leaves the computer**, and only Nova's own pages may write to the API.

---

## 5. Data

<p align="center"><img src="diagrams/topology.svg" alt="Runtime topology: the web app talks to FastAPI over REST and server-sent events; for recall FastAPI has Ollama embed the query, asks Chroma for the nearest memory ids, then hydrates those rows from Postgres; Kokoro turns text into speech." width="100%"></p>

*Figure: what talks to what, and the three hops of a recall.*

| Where | What |
|---|---|
| **Postgres** | Everything. One table per kind of record, most with a JSON `payload`. Alembic migrates it when the app starts |
| **Chroma** | Vectors and ids for moments, never words. Rebuilt from Postgres daily. Without it, recall compares every moment |
| **`system.data_dir`** | The key that signs receipts |

Three SHA-256 hash chains (`memory_audit`, `privacy_audit`, `safety_record_entry`) are checked daily. They show that a record
was changed; they cannot stop it. Nothing is encrypted at rest yet.

---

## 6. Models

One chat model does everything (`NOVA_MAIN_MODEL`, default `gemma4:e4b`), at two temperatures: `system1` reads and takes
notes, `system2` writes. A second, smaller model would be swapped in and out of memory every turn. `nomic-embed-text` makes
the vectors. All of it is Ollama, on this computer.

What works on a 7B model, learned by testing against one:

- Two or three instructions, not ten. The rest is ignored at random.
- An instruction beside the user's message is followed. The same line at the end of a long system prompt often is not.
- One careful call beats a draft and a refinement, and beats thinking first. Cut the stock sentences from what comes back.
- A memory it should show belongs beside the message, with examples of showing one.
- Worked examples as earlier turns, not as text in the instructions, both for JSON and for how Nova writes.
- "Don't" plants the idea. Say what to do.
- `context_tokens` must be set. Ollama's default window silently drops the start of the prompt, which is who Nova is.
  It is 16384. The reply still sees at most the last 20 messages (`api/transcript.py`): a bigger window is not a reason to show more.

---

## 7. Background jobs

`background/scheduler.py` runs what is due (`background/jobs.py`). Jobs that use the model wait until nobody is talking. When
each last ran is stored, so a weekly job that was due while the computer was off runs at the next start, and a failed one is
tried again within the hour.

| Job | How often | Does |
|---|---|---|
| `reminders` | minute | Says a reminder at its time |
| `proactive_check` | 15 min | Perhaps writes first |
| `unread_messages` | 10 min | Reads a message whose notes were never taken: the model stopped, or the app was closed |
| `sitting_notes` | 10 min | Writes down what a finished sitting was about |
| `memory_consolidation` | 6 h | Lets moments fade, turns repeated ones into a fact, merges and retires facts |
| `index_rebuild` | day | Makes Chroma match Postgres |
| `integrity_check` | day | Verifies the three chains |
| `distress_gap` | day | Notices silence after a hard conversation |
| `life_calendar` | day | Anniversaries and look-backs |
| `longitudinal_summary` | day | Writes last week, once |
| `goal_staleness` | week | Rests goals that went quiet |
| `pattern_detection` | week | Hard days, returning topics |
| `social_pattern_detection` | week | Patterns with people |
| `dependency_monitor` | week | Whether Nova is standing in for people |
| `narrative_arc` | week | Rewrites the current chapter |

---

## 8. Testing

```bash
pytest                                    # everything on SQLite, no services needed
NOVA_TEST_DATABASE_URL=postgresql+psycopg://nova@127.0.0.1/nova_test pytest tests/app
cd frontend && npm run test:e2e           # the built web app against the real backend
```

- `tests/app/` talks to the running app through its HTTP routes, with only the model scripted. **Every bug fix gets a test
  here.** Tests of mocked steps had passed for months while whole features did nothing.
- `tests/unit/` covers the arithmetic: decay, gates, patterns, dates, parsing.
- `evals/` measures the real model: crisis reading, note-taking and long conversations. See [`evals/README.md`](../evals/README.md).
- `frontend/e2e/` runs journeys in a browser, and accessibility checks on every page in all four lights.
