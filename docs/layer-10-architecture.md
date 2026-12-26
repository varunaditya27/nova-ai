# Layer 10 — Longitudinal Life

The longer story, written by Nova from what is on record and nothing else.

**Code:** `backend/layer10_longitudinal/`, run by jobs in `background/`; `api/records.py` hands it the record in
words.

<p align="center"><img src="diagrams/long-view.svg" alt="From the day's record Nova writes one entry a week, the chapter they are living in, and look-backs when a date comes round. Forgetting a memory unwrites everything written from it, and it is written again without it." width="100%"></p>

*Figure: what is written, from what, and what forgetting does to it.*

## Weeks (`weeks.py`)

When a week is over it gets one entry: what happened, what was new, which goals moved, one small thing she noticed,
and whether they sounded lighter or heavier than the week before. A week with a single conversation gets one plain
line. The first week does not call everything new.

## Chapters (`chapters.py`)

A chapter ends when something changes: a new job or course, a move, a loss, a relationship, their health. Never
because of the calendar, and nothing shorter than three weeks. The one they are living in is rewritten weekly, with
its theme, what grew, and the moments that made it. A closed one keeps the words it closed with.

## Look-backs (`looking_back.py`, `calendar.py`)

A month, a hundred days and each year with Nova, and the anniversary of everything big that happened, every year. An
anniversary gets a look back: what was going on around that day, what they were working toward, and what is different
now. A year with Nova gets the whole year, from its weeks.

## What keeps coming round (`rhythms.py`)

A weekday or an hour that tends to be harder, a topic they return to, one that lifts them, one that weighs on them.
Counted in different days, at least five, because one long Monday is not "Mondays". Shown under "What I've noticed",
and offered once in conversation.

## Only from evidence (`narration.py`)

Every entry is written from a list of dated lines, and stores which moments it was written from. With nothing to go on
there is a plain, true line and no model call. Three entries for other people come first as earlier turns, and an
entry that comes out as "I scored 27" or "they moved" instead of "you" is tried once more, then replaced by the plain
line. **Forgetting a moment unwrites every entry made from it**, and the jobs write them again from what is left.

## Decisions

- **Times are the user's.** Weeks run Monday to Sunday on their calendar.
- **A missed job runs at the next start.** A laptop is off on most Sunday nights.
