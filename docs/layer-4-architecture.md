# Layer 4 — Persona & Generation

Who is answering, and the answer.

**Code:** `backend/layer4_persona/`, called from `api/steps/replying.py` and `api/steps/noticing.py`.

## One reply

One model call writes it, from two pieces of text (`reply_brief.py`):

- **The system prompt**: who Nova is and how she writes, then what is always true: her own beliefs, the time and when
  they last spoke, how well they know each other, and what she knows about them. Every section is left out when it is
  empty. If she knows nothing yet, it says that.
- **A note beside the message**: what the message calls for, four lines at most, in order of importance, and last what
  they said before that this brings back, as something to say. The end of a long system prompt is where a 7B model
  stops listening; a note next to the message is followed. Memories used to sit in the system prompt, and she read
  them and never let it show. At the start of the note she used them in 2 replies of 16, at the end of it in 13.

Twelve short exchanges with other people come first as earlier turns, each with a note like the real ones. They show
the manner, and what to do with a memory: "43! From a 19 in March." The same lines quoted as instructions left her
saying "that sounds hard, how are you feeling about it?". A bare "hey" after a while apart has the last conversation
in its note, and what was left open; so has a first message that leans on it, like "he passed away" or "27 this time".

What may go in the note, first come first served: care after a crisis · something heavier than the rest · being asked
to stop being herself · the stance from Layer 3 · what Layer 1 noticed · an open thread · a goal · the chapter they
are in · something about their people · making room for people · an onboarding question. In a hard moment most of
these wait.

`reply_writer.py` then takes out what anybody would say: "that's amazing!", "I'm sorry to hear that", cheering at bad
news, a second question. "That's a long way up from the nine in January" stays, because the rest of the sentence is
hers. When next to nothing is left the model tries again, twice at most, and the fuller reply wins. A stray "Nova:",
an echo of the note and placeholders go too. After two questions in a row she says something instead of asking a
third, unless they asked her something. An answer about the past is left as it is.

Asked to remember something that nothing she holds mentions, she is told exactly that, by name, in place of the usual
note. A 7B model asked about a cat that is nowhere on record will otherwise describe the cat.

## How well they know each other

`relationship.py` counts sittings: *new* up to 3, *acquaintance* to 15, *developing* to 40, *established* to 100, then
*close*. Tie strength grows by at most 0.08 a sitting, more after a hard conversation and less the closer they are.
The stage changes how familiar she may be, what she may point out (Layer 5) and what she may write first about (Layer
6).

## How they like to talk

`style_learning.py` learns from how they write: how long, how formal, whether they like suggestions. Habits move by a
fifth at a time. **What they ask for counts at once**: "stop asking me questions", "don't give me advice". Joking,
bluntness and shop talk are read off their recent messages. All of it reaches the model as one plain line, and shows
on `/us`.

`length.py` picks the room for a reply: 400 to 1200 characters by mode, less late at night or in a bad stretch, more
or less with the length of their own messages.

## Staying herself

`drift_detector.py` notices being asked to stop being Nova (stay herself, lightly, and be curious what they are after)
and being told she is wrong (change her mind for a reason, not for pressure).

## Decisions

- **One careful call.** A draft and a refinement doubled the wait and lost facts. Making the model think first, or
  telling it what was wrong with its reply, made the reply worse. Cutting the stock sentences out costs nothing,
  because what a 7B model says after them is usually the good part.
- **No scores and no timestamps in a prompt.** By the time something is in the brief it is words.
- **Trust is something they did, not a number.** The page says how often they have told her something hard.

`python -m evals talking` and `years` hold conversations with the real model.
