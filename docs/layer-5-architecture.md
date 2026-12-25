# Layer 5 — Social Intelligence

The people in their life: who they are, what happened between them, and what keeps happening. Built only from what the
user said.

**Code:** `backend/layer5_relationship/`, called from `api/writers/people.py`, `api/steps/replying.py` and
`background/social_pattern_job.py`.

## Who someone is (`people.py`)

The Keeper names a person and a note about them. The relationship is read off how the user names them ("my sister
Priya"), never off a word elsewhere in the sentence. For each person Nova keeps: notes with their source, how the user
sounds when talking about them and whether that is getting better, when they were first and last mentioned, and how
often lately.

`standing` reads off the events whether someone **supports them** (twice or more, and more often than not) and whether
there is an **open conflict** (a fight in the last 45 days nobody has settled). Making up, or being back in touch,
settles it.

A person's line in the brief is their name, the word the user uses for them, and the latest note. When they are being
talked about it is up to six notes, how things stand, and how long Nova has known of them.

## What happened (`events.py`)

Eight kinds, from plain wording: a falling-out, making up, back in touch, being there, not being there, crossing a
line, setting a boundary, letting something go. Denials do not count. The Keeper's note says what it was about. A
missed event costs little; a wrong one tells someone they fought with a friend.

## What keeps happening (`patterns.py`)

Looked for once a week over the whole history, and spread over at least three weeks: three fights in one bad week are
one fight.

- the same fight again, by what it was about
- someone who was not there, more than once
- someone who keeps turning up for them
- someone they used to talk about a lot and have not mentioned for 45 days
- letting things go with more than one person
- talking about people less, month after month

## Whether to say it (`noticing.py`)

The default is silence. It takes an unhurried moment (casual, coaching or looking back), not late at night, no
distress, and knowing each other past the first weeks. In a bad stretch only good news about people is mentioned. Each
pattern is said once, and again only after 60 days if it has happened since. A fight that hurt is asked about once,
two days to three weeks later.

## Decisions

- **Never advise against a person, never build a case.** Patterns are offered as something Nova might be wrong about.
- **No model call of its own.** The Keeper already reads the turn; the wording rules are precise enough and can be
  tested.
- **People can be corrected and forgotten** on their page.
