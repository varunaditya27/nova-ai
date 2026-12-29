# Layer 2 — Memory

What Nova keeps, what comes to mind, and what is let go. This is the core of the whole system.

**Code:** `backend/layer2_memory/`, called from `api/steps/remembering.py` (recall), `api/writers/keeping.py`
(keeping), `background/consolidation_job.py` (fading) and `api/sittings.py` (the log).

<p align="center"><img src="diagrams/memory.svg" alt="A message is read by the Keeper after the reply and becomes facts, moments and situations. Moments fade unless they matter or come back; when several say the same thing they become one fact. A fact that changes keeps what it was before." width="100%"></p>

*Figure: what becomes of something they said.*

## Keeping

After each reply one model call, the **Keeper** (`keeper.py`), reads the exchange next to what is already known, and
returns everything worth keeping at once. Because it sees what is known it can tell a new fact from a repeated or a
changed one, and it can say that something has ended. A bare "ok" or "haha" is not read at all.

A change they did not spell out is easy to miss: "day shifts finally" says nothing about working nights. So a message
that sounds like a change gets one more call, which asks only which known facts it ends (`api/writers/outdated.py`).

| Kind | Example | Its life |
|---|---|---|
| **Fact** | "Lives in Pune" | Always in the brief. Said again, it gets surer. Changed, the new wording takes its place and remembers the old one and the day it changed. Ended with nothing in its place, it is kept for when they ask |
| **Moment** | "Her first talk went well; she was proud" | Has a date, a weight, a feeling and topics. Recalled by meaning. Fades |
| **Situation** | "Is preparing for semester exams" | Going on until they say it is over, or 45 days pass without a word |
| **What helps, what upsets** | "Don't give me pep talks" | In their own words. Always in the brief |
| **Person, goal, thread, life event** | | Handed to Layers 5, 7, 1 and 10 |

Every note names the message it came from. That is what makes forgetting possible (Layer 12).

**Who they are is what they said they are.** A name counts when they introduce themselves with it or were asked for
it; "thinking of calling it Chirag" names an app. A sentence with two facts in it is kept as two, so that one can
change. A fact not mentioned for half a year says when they told her: "in second year" was true then.

**The people in the examples are not them** (`keeper_checks.py`). A real run gave a student "Works at a bakery", out
of the Keeper's own prompt. A note that repeats an example counts only when they said something of the sort.

Notes are worded to be read in a year (`api/writers/wording.py`): "on friday" becomes a date, the Friday before when
it is something that happened and the one ahead when it is not. One event told in two messages of a sitting is one
moment. There is one place someone lives and one place they work, however it is worded.

**Nothing is missed for good.** A message is marked unread until the Keeper has been through it. If the model stopped,
or the app was closed in between, `background/unread_job.py` goes back to it, with the calendar and the conversation
as they were that day.

**The log** (`api/sittings.py`). When a sitting is over, half an hour after the last message, Nova writes a sentence
or two on what they told her, and the one thing they themselves said is still open, if there is one. When the
conversation opens with "he passed away", she sees the entry before it, to know who is meant, and what that one already said is not said again. A question of her own is
never what they left open, and her last word, which nobody answered, is not in it at all. The last three are in every
brief: they are why the next conversation is a continuation. A long sitting gets its note while it runs, because the
model only sees the last stretch of it.

## Recall

<p align="center"><img src="diagrams/recall.svg" alt="A message is compared with every moment by meaning; the few that clear the bar are weighed by importance, freshness and mood, and at most three get through. A question about a time, or a request to remember, brings the log, what used to be true, their own words and what they asked to have noted." width="100%"></p>

*Figure: from a message to what Nova has in mind when she answers.*

- **What the message is about decides** (`arbiter.py`). A moment needs a similarity of at least 0.55. Mood (up to
  0.06), strength and weight (0.03 each) only settle near-ties, and a moment that scores 0.12 less than the best one
  is left out. They used to be 60% of the score; ordered by meaning, the right memory of a year comes first for 28
  cues of 30 instead of 16.
- **What is still in view does not count.** Nobody remembers a thing back to you in the same breath.
- **At most three**, five when they ask her to remember. More feels like being watched.
- **Short messages** ("it went badly") are read together with what Nova had just asked.
- **"How was my October?"** is about no topic, so the log and the moments of that month are fetched by date
  (`api/looking_back.py`), with what was going on then. It goes beside the question, like a memory does.
- **"What did I tell you about…"** also brings what used to be so, and their own words from the message log.
- **Notes and reminders** she keeps for them (Layer 8) come back when the conversation is about them.
- **Nothing found is an answer.** The brief says so, and when they asked, it names what she has nothing about. This is
  what stops a 7B model from making a memory up.

With Chroma running, the 24 nearest moments are fetched from it. Without it, every moment is compared.

## Letting go

Every six hours `consolidation_job` lets strength decay by `0.02 × (1 − importance)` a day: an ordinary moment fades
in about six months, an important one in a year and a half. A reply that used a memory makes it stronger. **Faded
means a fresher one comes first when both fit, not that it is out of reach.** It once took a plainer cue, and after a
year that kept out most of what there was to remember: "I failed another test" found neither of the two before it.
Only the user deletes, or picks a day for it.

After 50 new moments, or two weeks, it also looks for:

- **the same thing said three times** (similarity 0.85 to every other in the group): the moments become one fact and
  rest. Moments of weight 0.8 and up, and any they pinned or corrected, are never folded into a generality;
- **two facts that say the same, or contradict each other**: a short question to the model settles it, and only the
  older one can go.

## Nova's own beliefs

She holds a few beliefs about herself (`identity.py`). Each reason to doubt one adds up across conversations until
there are enough for how central it is; then it is reworded, and what she used to think stays on record. The safety
policies cannot change.

## Trust

`audit.py`: each change to a memory is an entry in a SHA-256 hash chain, with the reason. Memory (`/memory`) shows and
corrects all of it.

## Decisions

- **Facts are not recalled, they are known.** When facts competed for three recall slots, Nova forgot names.
- **One Keeper instead of five extractors.** Separately, none could tell a new fact from an old one, and nothing ever
  ended.
- **What changed is kept.** Someone who moved to Delhi has still lived in Pune.
- **The feeling is part of the memory.** Recall says "(a good moment, they were proud)"; how it was for them is half
  of what there is to remember.

`python -m evals recall`, `keeping` and `years` measure this layer against the real model
([`evals/README.md`](../evals/README.md)).

A message that states something lasting but yielded no fact is read once more for facts alone, and a memory a reply was
handed in the past week waits unless the message is plainly about it.

A moment that settles something they were waiting on points at that open thread (Layer 1), and recall says what it was
about. It is a pointer, so forgetting the message that named the thing leaves no words of it behind.
