# Layer 1 — Input Perception

What can be known about a message before reading it: when it came, after how long, and how it was written.

**Code:** `backend/layer1_input/` (`times.py`, `signals.py`, `threads.py`), called from `api/steps/listening.py`.

## What it does

**Time in words** (`times.py`). The day has six parts: morning from 6, afternoon from 12, evening from 17, night from
21, late night from 23, early morning from 3. `make_fuzzy_labeler` turns a stored moment into what a person would say:
"yesterday", "on Tuesday", "three weeks ago", "last month, in November". This is the only way time reaches the model.

**How it was written** (`signals.py`). `vulnerability` is one number from 0 to 1, made of the hour (30%) and the
writing (70%): how long they waited before typing, a long draft cut short, a message much longer or shorter than
theirs usually are, and whether they opened the conversation. It rises a little when the hour or the silence is
unusual *for them*. Layer 3 weighs the words with it. It is never shown and never in a prompt.

`worth_noticing` is the part a friend would notice too, in words, and usually nothing:

| What happened | What the reply is told |
|---|---|
| The longest silence the two have had | Be glad they are back, and don't make them explain it |
| A small hour they are hardly ever up at | You could wonder what is keeping them awake |
| A draft of 60 characters or more, cut to less than half | They may have more to say. Leave room, don't press |

Nothing counts as unusual before five sittings.

**Open threads** (`threads.py`). Something they said was coming up ("my interview is on Friday"). Once its day has
passed Nova asks how it went, the one that mattered most to them first. Asked about once, it rests three days; three
weeks after its day it expires.

## Where the signals come from

The browser sends two things with a message: when typing began and the longest the draft ever was
(`frontend/lib/hooks/useChatStream.ts`). Everything else, their rhythm included, is read off the last 200 messages.

## Decisions

- **A draft's length, not a count of deletions.** Backspaces measured how well people type. A draft that shrank says
  something was held back.
- **A person's own rhythm is the yardstick.** Writing at 2 am means nothing from someone who always does.
- **Pictures, documents and tone of voice are not here.** They need a vision model, a place to keep files, and
  something that listens. They are in [`PENDING_WORK.md`](PENDING_WORK.md) until then.
