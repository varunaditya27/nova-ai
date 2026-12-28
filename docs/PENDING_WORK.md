# Nova AI — Pending work

The open items of [`POLISH_BACKLOG.md`](POLISH_BACKLOG.md), most useful first. Mark an item `[done, DATE]` there and take it out here, in the
same change.

## Worth doing

- **"You never told me" when they did.** A question about the past counts as unknown unless its words are literally in what Nova holds: "which city" misses "Lives in Hyderabad" (`api/steps/replying.py::_unknown`).
- **Encryption at rest.** Postgres and Chroma hold plaintext. The practical choices are disk encryption, documented today, or encrypting the JSON payloads with a key from the system
  keychain. The second breaks searching inside words, so it needs a decision first.
- **Crisis wording in Hindi and Kannada.** The word patterns are English. Layer 3's model reads other languages, which is one reader
  where English has two. Needs phrases checked by people who speak them.
- **Notifications outside the app.** When Nova writes first and the app is closed, it waits there. With a tab open in the
  background the browser already shows a notification; with none open it would take a push service, which means sending something off this computer.

## Only if there is a reason

- **Pictures and documents.** Needs a vision model that fits beside the 7B one, and somewhere to keep a file. Code that turned one into text for
  the rest of the system existed with nothing that ever sent one; it was taken out.
- **Tone of voice.** Speech becomes text, and how it sounded is lost. Needs something that measures pitch and pace while transcribing, and a few weeks of
  one person's voice to compare with. The arithmetic for it was taken out with nothing to feed it.
- **More than one device.** An export, locked if you like, moves Nova from one computer to another. Two at once would need something that sends
  changes, and rules for when both changed.
- **More tools.** Calendar and email need real accounts. Add one when something real happens at the other end.
- **More than one person.** Every row has a `user_id`, but there is no sign-in, and `app.default_user_id` is used throughout.
