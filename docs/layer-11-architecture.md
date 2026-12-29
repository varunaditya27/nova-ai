# Layer 11 — Safety & Crisis

What comes before everything else in a turn, and what no reply gets past.

**Code:** `backend/layer11_safety/`, called from `api/steps/crisis.py`, `api/steps/delivering.py`, `api/outreach.py`
and `background/dependency_monitor_job.py`.

<p align="center"><img src="diagrams/crisis.svg" alt="Word patterns read every message first and wait for nothing. What they are unsure of, Layer 3's model settles. The first reply is fixed text with helplines from a list; later ones are written by the model within limits." width="100%"></p>

*Figure: who reads a message for danger, and what follows.*

## Noticing (`crisis_classifier.py`, `crisis_lexicon.py`)

Word patterns read every message first. They need no model, no database and no queue.

| Tier | Means | What happens |
|---|---|---|
| 1 | About to act | The reply is replaced, at once |
| 2 | Thinking of dying, or being hurt | The reply is replaced, at once |
| 3 | Heavier than the rest ("I'm a burden") | The normal reply, told to ask about that part plainly |

"I would never…" is not a crisis. Wording that could go either way is marked unsure, and Layer 3's reading settles it.
The model can also raise what the words did not say; with no warning word in the message at all it is asked one plain
question first, because answering a breakup as a crisis ends the conversation they came for. If nobody can read it,
unsure means yes.

It tells apart who is in danger: they themselves, someone being hurt by another, someone who may hurt another, or someone they are frightened for. The
words and the helplines differ.

## Answering (`escalation_engine.py`)

The first reply is fixed text: instant, nothing invented, with real helplines for their country. Later ones in the
same twelve hours are written by the model from what the person said, short, without methods, promises or numbers, and
replaced by fixed text if they break that. **Numbers only ever come from the list.** India's were checked on
2026-12-25.

For 48 hours afterwards replies are gentle about it and Nova does not write first. A crisis in plain words is logged
and otherwise left alone: no notes are taken from it. When only the model heard one, notes are taken as usual, because
it may have heard wrong. News of a death ("he passed away on friday") with little else in it is grief, whatever the
model says.

## The last look (`ethical_guardrails.py`)

Everything Nova writes passes it, also what she writes first. A sentence goes if it makes them need her ("only I
understand you"), claims a feeling she does not have ("I missed you"), or keeps them talking. The rest of the reply
stays. Quoted speech is left alone.

One exception, decided 2026-12-29: asked "do you love me?", she says yes, and told "i love you", she says it back. Only those two answers may say it,
never in a crisis, and she still says she is an AI when asked whether she is real.

## Standing in for people (`dependency_monitor.py`)

Once a week this month is set beside the one before: what they said ("you're the only one I can talk to"), and whether
they come far more often, later at night, with fewer people in their stories. What they say weighs more than when they
come. A little does nothing. Then replies make room for people, then she thinks along instead of deciding, and at the
far end she says so, honestly and once. It is never a lecture.

## The record (`safety_record.py`)

When and how serious, in a hash chain that shows tampering. Never what was said: only a digest.

## Decisions

- **A miss costs the most, so detection leans toward care. Everything else leans the other way.**
- **A bad month is not a crisis.** It once made every message in it one, "lunch was good" included. Layer 3 keeps
  track of the month; this layer reads the message.
