# Layer 8 — Tools & Actions

Doing what they ask: reminders Nova says at their time, and notes she keeps.

**Code:** `backend/layer8_tools/`, called from `api/steps/tools.py`, `api/routes/tools.py` and
`background/reminders_job.py`.

## A request, never a keyword (`intent_routing.py`)

"Remind me to call mom at 6", "note down that…", "clear all my notes", "mark the dentist done". "My meeting stresses
me out" is conversation. No model call: fixed wordings, and `api/when.py` reads the time. A turn that is an errand
skips the writing step and is answered in Nova's words.

If the time is missing she asks for it, and the next message can answer. If they move on, so does she.

## Doing it (`tools.py`)

Reminders and notes are the same thing, one with a time. They can be added, listed, ticked off, removed and cleared,
in conversation or on `/errands`.

- **Clearing everything asks first.** The yes goes with an id, works once, and runs out after 15 minutes, so a "yes"
  to something else clears nothing.
- **Everything can be undone**, also after a restart: an action remembers what to go back to, and removed things keep
  their row.
- **A reminder arrives as a message** in the conversation, within a minute of its time. If the computer was off, it
  comes later and says so.

## Part of what she remembers

A note comes back when the conversation is about it: "what was the hostel wifi password?" is a question for her, not
for a page. Forgetting the message a note or a reminder came from forgets that too, along with what she said about it.

## Decisions

- **Only what really happens.** Calendar, email and web search once reported success and did nothing. They come back
  when there is something real at the other end.
- **One class instead of a plugin system.** Two kinds that differ in a due date do not need one, nor six tiers of
  confirmation for one question.
