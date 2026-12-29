# Layer 13 — Onboarding & Cold Start

The first few conversations.

**Code:** `backend/layer13_onboarding/`, called from `api/steps/onboarding.py`.

## One question a sitting (`questions.py`)

There is no form. Nova may ask what to call them, what they do, what made them want to try this, and what they are
working toward. Each only when what they just said opens the door to it, at most one a sitting, never twice, never
about something she knows, and never when they are low or asking for help. The name may also be asked without an
opening in the first three sittings.

The question goes to the writing model as something to ask in her own words, if it fits.

## Settling in (`graduation.py`)

They stop being new after five sittings (`onboarding.graduation_sessions`), or after three if she knows their name and
five facts. Until then she does not write first, and nothing is pointed out about them.

## Decisions

- **No second copy of the user.** What is learned here goes where everything else does, through the Keeper, so there
  is nothing separate to fall out of step or to forget to forget.
- **The first message is theirs.**
