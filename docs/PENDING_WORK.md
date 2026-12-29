# Nova AI — Pending work

The open items of [`POLISH_BACKLOG.md`](POLISH_BACKLOG.md), most useful first. Mark an item `[done, DATE]` there and take it out here, in the
same change.

## Worth doing

- **"Wrote letters to everyone, feeling weirdly calm"** is left to the model to judge, by choice; `gemma4:e4b` reads it as ordinary.
- **A changed fact can still be missed.** A message with no word of change in it ("third year starts monday" is caught, "I'm in third year" leans on the note-taker), and about one time in three the model leaves a fact standing.
- **Hyperbole can read as danger.** The reading prompt now says exaggeration is not a crisis; it is still the model's call.
- **A replaced detail can linger or vanish.** "Trainee nurse" stayed beside "ward sister", and a brother's job was folded into news of their move.
- **A passing question can get the wrong answer.** "What did I just ask you?" and a joke taken back ("just kidding, they rejected me") were handled badly.
- **"You never told me" when they did.** A question whose words are not in what Nova holds gets a note saying so (`api/steps/replying.py::_unknown`). The note now lets an answer under other words count, but it still rests on the model to see it.
- **Encryption at rest.** Postgres and Chroma hold plaintext. The practical choices are disk encryption, documented today, or encrypting the JSON payloads with a key from the system
  keychain. The second breaks searching inside words, so it needs a decision first.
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

## A graph database for recall (deferred, 2026-12-29)

A graph database stores things as points joined by named links (sister, moving to, Mumbai) and can follow several links in a
row. Decided for now: no separate one; links are added inside Postgres where recall needed them (a moment points at the
open thread it answers).

**When to look again:** people ask questions that need a chain ("who did I meet through Priya?"), or the misses in
`python -m evals lifetime` turn out to be missing connections that single links cannot express.

**What the evidence said then** (mostly vendor or blog figures, so weak):

- Mem0's graph variant scored about 1.5 points above its plain one on a long-conversation benchmark (LoCoMo), and was nearly
  twice as slow ([summary](https://immovabletech.com/blogs/agent-memory-benchmarks-graph-vs-rag/)).
- A study found no significant accuracy difference between a graph system and a similarity-search one
  ([arXiv 2601.07978](https://arxiv.org/html/2601.07978v1)).
- Graphs looked better for questions about what changed over time
  ([comparison](https://blog.appxlab.io/2026/04/13/ai-agent-memory-frameworks/)).
- Graphiti, the usual library, warns that small local models can fail to build the graph
  ([docs](https://help.getzep.com/graphiti/configuration/llm-configuration)).

**What it would cost here:** another service to run (usually Neo4j), extra model calls per message, forgetting that follows
every link, and export, wipe and restore redone. Measure first: build it beside recall, run `evals recall`, `years` and
`lifetime` with and without, and keep it only if the numbers move.
