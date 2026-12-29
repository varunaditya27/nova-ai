# Nova AI — Pending work

The open items of [`POLISH_BACKLOG.md`](POLISH_BACKLOG.md), most useful first. Mark an item `[done, DATE]` there and take it out here, in the
same change.

## Worth doing

- **"Wrote letters to everyone, feeling weirdly calm"** is left to the model to judge, by choice; `gemma4:e4b` reads it as ordinary.
- **A changed fact can still be missed.** A message with no word of change in it ("third year starts monday" is caught, "I'm in third year" leans on the note-taker), and about one time in three the model leaves a fact standing.
- **Facts still missed.** About one message in three that states something lasting is kept only as a moment: a child's name, somebody abroad, retiring (`python -m evals keeping`, the "facts" lines).
- **Worry about a friend gets the reply meant for them.** "My friend wants to disappear" asks the user whether they are thinking of ending their life.
- **Hyperbole can read as danger.** "If my dad finds out I'm dead" got the crisis reply.
- **The same hard moment comes back.** One bad evening was brought up on most low messages for weeks.
- **A passing question can get the wrong answer.** "What did I just ask you?" and a joke taken back ("just kidding, they rejected me") were handled badly.
- **"You never told me" when they did.** A question whose words are not in what Nova holds gets a note saying so (`api/steps/replying.py::_unknown`). The note now lets an answer under other words count, but it still rests on the model to see it.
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

## Removed in `nova-v2`, to bring back later

Taken out because nothing real fed or used them. The old code is on `main` as of `c857e09` (`git show c857e09:<path>`); treat it as a
sketch of the idea, since the layers around it have changed. The full list of smaller removals is in [`POLISH_BACKLOG.md`](POLISH_BACKLOG.md).

| Feature | Old code | Needed before it is worth building |
|---|---|---|
| Calendar, email, web search | the plugins folder under `backend/layer8_tools/` | Real accounts or a search service, and a decision on sending data off this computer |
| Device sync | the sync coordinator (Layer 12), its route and its store | A client that sends changes, and rules for when both sides changed |
| Pictures and documents | the multimodal normalizer (Layer 1) | A vision model that fits beside the chat model, and somewhere to keep files |
| Tone of voice | the prosody extractor (Layer 1) | Pitch and pace measured while transcribing, and weeks of one voice to compare with |
| Coaching on relationships | the coaching files (Layer 5) | A clear idea of when advice about people is welcome |
| Introducing features gradually | feature pacing (Layer 13) | Features that would benefit from being held back |
