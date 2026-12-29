# Layer 9 — Output & Interaction

How a finished, checked reply lands: what it looks like, how fast it appears, how it sounds. Nothing here can add
words.

**Code:** `backend/layer9_output/`, called from `api/steps/delivering.py`, `api/streaming.py` and
`api/routes/voice.py`.

## Layout (`format_adapter.py`)

Conversation is prose. Lists and bold stay in a technical or planning reply, or for someone who asked for bullets;
headings and rules never do. In a hard moment nothing is decorated. One emoji at most, only if they use them
themselves, and never in a crisis, a hard moment or a technical answer. Whatever is inside a code block is not
touched.

## Pace (`pacing.py`)

The reply exists in full before the first word is shown. Each word waits a few hundredths of a second, longer at the
end of a sentence, slower in a hard moment and late at night, and a long answer speeds up so that it is never more
than nine seconds. There is no pretend thinking time: on a local model the real kind is long enough.

## Voice (`speech.py`, `infra/speech.py`)

The reply as SSML, with the rate, pitch and pauses of the moment, for Kokoro to read. Code and links are said as "on
the screen". Speech to text is `speaches`. Both are optional: without them the buttons are not there, and the reply is
already on the screen.

## What they asked for (`user_format_profile.py`)

"Keep it short", "use bullet points", "no markdown": it sticks at the first asking. It has to be said to Nova; "I made
a shopping list" is not a request for bullets. Their use of emoji is a habit and moves slowly.

## Decisions

- **Everything is checked before anything is shown.** Streaming the model's tokens would put words on the screen that
  the guardrails might take back.
- **No fillers and no fake typing mistakes.** They made people wait for a reply that was done.
