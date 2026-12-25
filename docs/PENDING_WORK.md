# Nova AI — Pending work

The open items of [`POLISH_BACKLOG.md`](POLISH_BACKLOG.md), most useful first. Mark an item `[done, DATE]` there and take it out here, in the
same change.

## Worth doing

- **Encryption at rest.** Postgres and Chroma hold plaintext. SQLCipher was designed (Layer 12 §3) for an on-device database Nova no longer
  uses. The practical choices are disk encryption, documented today, or encrypting the JSON payloads with a key from the system
  keychain. The second breaks searching inside words, so it needs a decision first.
- **Crisis wording in Hindi and Kannada.** The word patterns are English. Layer 3's model reads other languages, which is one reader
  where English has two. Needs phrases checked by people who speak them.
- **Notifications outside the app.** When Nova writes first and the app is closed, it waits there. A browser notification while a tab is open
  in the background is the smallest useful step.
- **Moving between devices.** `/sync/*` stores encrypted deltas and works, but nothing sends any. Until something does, export and import is
  the way.

## Only if there is a reason

- **Pictures and documents.** Layer 1 can describe them to the rest of the system, but there is no vision model and nowhere to keep a file.
- **Tone of voice.** Speech becomes text; how it sounded is lost. Layer 1 has the arithmetic, and nothing measures it.
- **More tools.** Calendar and email need real accounts. Add one when something real happens at the other end.
- **More than one person.** Every row has a `user_id`, but there is no sign-in, and `app.default_user_id` is used throughout.
