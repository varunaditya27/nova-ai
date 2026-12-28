# Layer 6 — Proactive Engagement

When Nova writes first. Silence is the default.

**Code:** `backend/layer6_proactivity/`, run by `api/outreach.py` every 15 minutes.

<p align="center"><img src="diagrams/writing-first.svg" alt="Reasons to write come from threads, hard conversations, goals, dates, look-backs and patterns. Most of the time the answer to whether now is a good moment is no. One message is written in her own prompt, checked, rewritten once, and otherwise not sent." width="100%"></p>

*Figure: from a reason to a message, or to nothing.*

## Reasons (`intake.py`)

| Reason | From | It makes sense for |
|---|---|---|
| Something was coming up and its day has passed | Layer 1 | 7 days |
| A hard conversation, then three days of silence | `distress_gap` job | 14 days |
| A long silence: ten days, or three times their usual gap | `distress_gap` job | 30 days, once per silence |
| A date on a goal is a day away | Layer 7 | 5 days, once per date |
| A day come round | Layer 10 | 3 days |
| A look back | Layer 10 | 14 days |
| A pattern about them | Layer 10 | 20 days |

## Is now all right? (`choosing.py`)

Not if they turned it off or asked for quiet, are new, are asleep (late night, early morning), are never around at
this part of the day, wrote in the last five minutes, already got one today, or came through a crisis in the last 48
hours. After a message there are at least two days until the next one, and each one in a row left unanswered doubles
that, up to three weeks. A follow-up on something heavy (surgery, an exam, a funeral) does not wait out that gap; it still
keeps to one a day.

**In a very bad stretch** only what shows she remembers them goes out: a check-in, a thread, a hello. No goals, no
observations.

## Which one?

By what it is worth, how soon it runs out, whether they are having a hard time (then care comes first), and **how that
kind has gone over**: what they do not answer comes up less.

## The words (`message.py`)

Nova's own prompt writes it, the same one a reply uses, told why she is writing, with a message of each kind to other
people as earlier turns. Without those she wrote "we marked another chapter" on the day a grandfather had died. The
tone follows what they felt about it: a dreaded interview is not asked about cheerfully. It must be short, ask one
thing at most, not assume how something went, and pass the guardrails. It gets a second try with the reason the first
one failed. After that nothing is sent: there is no stock text.

It arrives **as a message in the conversation**. She remembers having said it, an answer to it is an answer, and
`/proactive/stream` tells an open app.

## Decisions

- **A reason can only be used once.** Its id is made from what it is about.
- **Answering counts, however quickly.**
- **Reminders are not outreach.** They were asked for, and always come (Layer 8).
