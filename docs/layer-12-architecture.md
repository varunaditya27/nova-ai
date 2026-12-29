# Layer 12 — Privacy & Data

What makes the promise of a private companion something you can check instead of something you are told.

**Code:** `backend/layer12_privacy/`, `api/forgetting.py`, `api/traces.py`, `infra/db/archive.py`,
`infra/locked_copy.py`.

<p align="center"><img src="diagrams/forgetting.svg" alt="Asked to forget a message or a memory, Nova follows it to every note taken from it, unwrites what was written about it, and hands back a signed receipt that does not say what it was." width="100%"></p>

*Figure: what one request to forget reaches.*

## Forgetting

Every note Nova takes names the message it came from. `api/traces.py` follows a message to all of them: facts and what
they used to be, moments, situations, people and what happened with them, goals and what was said about them, threads,
reminders and notes, life events and their anniversaries, the log of that sitting, what Nova sent because of it, the
message and her reply. Entries written from a forgotten moment (weeks, chapters, look-backs, years) are thrown away
and written again without it.

What they also said elsewhere stays: a fact with two sources loses one.

In return there is a **receipt** (`receipts.py`): that something of this kind was forgotten, when, and in how many
places, signed with a key made on this computer. It never says what. Anyone can check one on `/privacy`.

## Correcting (`correction_interface.py`)

Reword a memory, keep it for good, say it is not a big deal, or pick the day it should be forgotten. Facts, names,
situations, people and the log of a sitting can be corrected where they are shown.

## Taking it along

One file holds everything (`/privacy`): plain JSON, or **locked with a passphrase** (scrypt and AES), which nobody can
recover. It opens in an empty Nova on another computer. Erasing everything needs a typed phrase.

## Noticing tampering

Three hash chains, over memory changes, forgetting and safety events, are checked every day. They show that a record
was changed. They cannot stop it.

## What it does not do

The database is not encrypted on disk; the README says so. There is no sign-in: whoever can open the page is the user,
everything is bound to this computer, and requests from other sites are refused.

## Decisions

- **A copy to carry instead of a sync service.** A relay for encrypted changes existed with nothing that ever sent
  one, while the page said devices could keep each other up to date. It is gone.
- **Encryption from a library.** The hand-written cipher went with it.
