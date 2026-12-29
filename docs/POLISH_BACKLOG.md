# Nova AI — Polish backlog

What was found while auditing Nova and what became of it. What is still open is in [`PENDING_WORK.md`](PENDING_WORK.md). The log of the audits
before `nova-v2` described code that no longer exists; it is in the history of this file (`git show 7bda4d4:docs/POLISH_BACKLOG.md`).

---

## The rebuild of 2026-12-25

A second look at the whole app, by talking to it instead of reading it. The tests were green while much of it did nothing, because they
mocked the steps they were testing. What follows was all `[done]` on the `nova-v2` branch, each with a test that goes through the running app.

**Safety**
- "I don't know, I just want to die" was not noticed: a word between "I" and "want" hid it.
- Harm by others and harm to others were answered with the words for suicide.
- A crisis could wait behind the previous turn's notes. It now waits for nothing.

**Memory and truth**
- Facts competed for three recall slots, so Nova forgot names. They are always present now.
- Situations never ended; "tomorrow" was stored as "tomorrow".
- Conversation history lived in process memory and was lost at every restart.
- Forgetting left traces in facts, people, threads, chapters, outreach and under later replies.
- The integrity check raised false alarms: an id that changed shape in JSON, a wipe, or two writers at once looked like tampering.

**Conversation**
- The two-stage reply doubled the wait and blurred the answer. One call writes it.
- Instructions at the end of the system prompt were ignored by the model; they moved beside the message.
- Ollama's default window dropped the start of long prompts, which is who Nova is.
- Code lost its indentation. Thinking pauses and pretend typing made people wait for a finished reply.

**Reaching out**
- Nova could never write first: items read back from the database crashed the gate.
- Outreach was a card nobody saw. It is now a message in the conversation.
- Each goal could be asked about once, ever. Quiet goals were marked abandoned.
- Weekly jobs were skipped whenever the computer was off at the right minute.

**Tools**
- Calendar, email and web search pretended to work. They are gone. Reminders used to be stored and never said.

**Around it**
- Any website open in the same browser could write to the API.
- Every date was worked out in the server's zone.
- The database was never migrated, only created.
- The app gave no reason when Ollama was not running or the model was missing.

---

## Everything counts for something, 2026-12-25

The question for every number, label and field in the 13 layers: *would this change what Nova says, remembers or shows?* If yes, it was wired and tested through a
real turn. If not, it went.

**Now used**
- How a message was written: a long draft cut short, an unusual hour, the longest silence (Layer 1).
- What a fact was before, and when it changed or ended; how often something was said; the feeling in a memory (Layer 2).
- How long something has weighed on them (Layer 3).
- What they ask for in how she talks, at once; how often they opened up (Layer 4).
- Who supports them, open fights, how often someone comes up, who went quiet (Layer 5).
- What they felt about a thing before being asked how it went; which kinds of message they answer (Layer 6).
- Why they want a goal, what is in the way and since when, what helps; steps ticked off by talking (Layer 7).
- Notes and reminders as something she remembers, and that can be forgotten with the message (Layer 8).
- What was new in a week, what moved, how it compared; the moments of a chapter (Layer 10).
- The third tier of concern; late nights, frequency and fewer people as signs of leaning on her (Layer 11).
- Encryption, for a copy you can lock (Layer 12).

**Found on the way**
- Repeating a fact never made it surer, a changed one overwrote the old, and one that ended was lost.
- The feeling label of a message was never stored, so every week looked neutral.
- Quick answers to what Nova wrote first did not count as answers.
- Outreach picked its tone from how strong a feeling was, not which: a dreaded interview got a cheerful message.
- Fights were never settled, support never noticed, and "she went through a breakup" read as a boundary crossed.
- "Mondays are hard" could come from a single Monday.
- A goal Nova had paused was in no list at all. "I finished the resume" finished the goal of getting a job.
- A month of low mood could answer any message, "lunch was good" included, with helplines.
- The top two steps of the dependency check could never be reached: only four of its fourteen signs had a detector.
- Forgetting a memory left it in weekly entries and years; forgetting a message left the note or reminder it had asked for.
- The Privacy page said devices could keep each other up to date. Nothing did that.
- A question about code could be read as good news and answered with a celebration; most technical questions as small talk.
- Entries in the log of conversations invented what was "left open", one of them out of the prompt's own example, and called a grandfather
  a father. They are now read, not written: only what was said, and nothing open unless they said so.
- An old conversation whose note was taken back by forgetting was never written up again.
- On a phone, the tabs of Our story pushed the page wider than the screen.
- Nova remembered and did not let it show: memories sat in the system prompt, and most replies opened with "That's amazing!" or "That must be hard".
- "He passed away on friday" was dated to the coming Friday, and "last month" to this one. Every past weekday was a week off, anniversaries included.
- A message the model could not read behind the reply, because it stopped or the app was closed, was never read again. Whatever it said was lost.
- "Living in the hostel" and "Lives in Kuvempunagar" were both true at once.
- Nova's own questions ended up in the log as things they had left open.
- "Thinking of calling it Chirag" renamed the person: every note after it said Chirag.
- An exam was never asked about afterwards: "The OS exam" was too short to count as something to say.
- The weekly entry and the chapter were written in the voice of the person they were about ("I scored 27 out of 30").
- "Cisco rejected me", said a while after talking about an app, was noted as Cisco rejecting the app. A break-up was filed as a small thing.
- Once in a while the Keeper kept its own worked examples as true: "Works at a bakery", "Lives with cousin Tara". Nova then asked about the bakery.
- "He passed away on friday" was once answered with helplines, and the death was then left out of everything she remembers. She asked how he was doing in hospital.
- The day after anything big, she looked back at it: "0 years since: Got the internship". It could go out as a message too.
- If the conversation could not be loaded, Talk said "Say the first thing", as if there had never been one.
- A day in Our story ran from 5:30 in the morning to 5:30 the next in India: it asked for the day in Greenwich.
- A memory opened inside the page and not over it, cut off at the edges; in the dark the page behind turned white.
- Half a message was lost on a look at another page. Two replies could be read aloud at once.
- Suggestions ("How about eggs?") were taken for questions and dropped after two of those.
- After a few months most memories had faded, and a faded one had to be asked for almost by name.
- "How was my September?" was answered with whatever had been said just before it.
- Before she knew their name, notes read "Meghana and them broke up".
- On a slow computer she asked for a name she had been given a minute before: the notes were still being written.
- The log of a conversation repeated the one before it, so an app started in July was "developed in September". The check for "he" and "she"
  read its own label, "Them:", and always said yes.
- On the welcome page the name of the chapter stood on top of the text on ordinary laptops. On Memory, a group with nothing in it was a bare heading.
- The page of errands showed the oldest first, and listed looking at a list as something done.

**Removed**, because nothing used it and nothing sensible would
- Layer 1: the picture, document and voice-tone pipeline; reply-latency classes, message bursts, a count of deletions.
- Layer 3: the empathy hypothesis and a second mismatch detector. Layer 4: persona tables, a tone calibrator, voice parameters and the trust score.
- Layer 5: links between people, the coaching detector, a second model call for events. Layer 6: a parallel message writer.
- Layer 7: momentum, tentative and archived goals. Layer 8: the plugin system, six kinds of risk and confirmation.
- Layer 10: scores for resilience and life balance, and lifetime tallies nobody saw. Layer 11: longitudinal crisis scoring, ten undetectable signs, intervention scripts, soft guardrails, logs of checks.
- Layer 12: the device relay, its table and conflict rules, and a hand-written cipher.
- Columns that were written and never read, and the endpoints and response fields the app never asked for.

---

## Before merging, 2026-12-28

- `[done]` "Forget everything" waited for the note-taker before it stopped new turns, so notes from a turn still running could be written during the wipe.
- `[done]` Nothing tested that a database from before `nova-v2` upgrades with its rows.
- `[done]` The context window is 16384 (was 8192). It fits an 8 GB card with `gemma4:e4b`; 32768 pushes the embedding model off it. Showing 40 messages instead of 20 was tried and not kept: no gain on the year-long eval.
- `[done]` The search of their own words skipped the last 20 messages even after a break, when only 2 are shown, so what lay between was neither seen nor searched.
- Open: a question about the past is answered "you never told me" when its words are not literally in what Nova holds ("which city" against "Lives in Hyderabad"; `api/steps/replying.py::_unknown`).

## Talking to it over months, 2026-12-29

A five-month and a three-week scenario on the real model, awkward and crisis messages, and every page in a browser.

- `[done]` A question to Nova ("what's my locker code?") saved her own guess as their memory.
- `[done]` "Note that ..." saved no note, "actually cancel the licence reminder" did nothing and then removed a different reminder, and "remind me tomorrow to ..." kept "morrow to ...".
- `[done]` Things that help or upset them were invented from errands and questions, and real requests ("don't tell me I did my best") were missed or reversed.
- `[done]` They appeared among their own people, as did a workplace and a patient; a corrected name left two people; a friend became a partner.
- `[done]` A short question about the past was searched together with Nova's last reply, and found the wrong thing.
- `[done]` Old messages were handed over as the answer, so she named a job they had left.
- `[done]` A message near the 8,000-character limit failed the whole turn: the search model takes less.
- `[done]` "I've been saving up my pills" was not read as a crisis.
- `[done]` The evals passed local times, which the test database read as universal time.
- `[done]` A goal stopped for now ("I've stopped running, my knee's bad") was filed as given up. It is paused; only words of giving up drop it.
- `[done]` A follow-up on something heavy waited out the longer gap after unanswered messages, and came days late. It skips the gap, still at most one a day.
- `[done]` The weekly story and chapters wrote about them by name, to them ("Dev was worried because your mum's...").
- `[done]` The default model is `gemma4:e4b` (was `qwen2.5:7b`): it did better on the year-long eval and in the live scenarios.
- `[done]` A change they did not spell out left the old fact standing ("day shifts finally" beside "works night shifts"). A message that sounds like a change now gets one more call that asks which facts it ends (`api/writers/outdated.py`).
- `[done]` Asked about now, she was still handed old messages that newer facts had replaced.
- `[done]` A low mood about people, or a question about herself, was treated as asking for advice.
- `[done]` Low moments got their own words handed back ("The movies. What were they watching?"), because the note asked for one detail of what they said.
- `[done]` An unused type (`NoteKey`) and an unused test library (`@testing-library/user-event`) removed; an unused-code scan found nothing else.
- `[done]` "What am I training for?" got "you haven't told me" with a 10k goal on file, 8 times in 8: the note ordered that answer whenever the question's words were nowhere in what she held.
- `[done]` Asked whether she loves them, she sidestepped. She now says yes (their choice); every other claimed feeling is still removed.
- `[done]` A writing example leaked into a reply ("did you take the one with the balcony?" to someone with no flat). A sentence that borrows from the examples, unprompted, is now dropped.
- `[done]` Voice tuned to their picks: says "love you too", cheers good news, teases small talk, and pushes back on bad news when she remembers something that answers it.

## Six invented people, 2026-12-29

- `[done]` Asked to be reminded in other words ("day after tomorrow", "ping me"), nothing was saved and she said it was. More phrasings are requests, and a reply no tool wrote can no longer claim a reminder.
- `[done]` "Giving away my things, I won't need them" was not read as a warning.
- `[done]` A teasing note reached ordinary questions; a "push back" note turned every memory into "you handled that"; "YES." was copied into bereavements. All three removed or filtered.
- `[done]` A name with a courtesy title ("Iqbal bhai") was saved as family.
- `[done]` Asked to forget something in words, she argued; she now says where Forget is.
- `[done]` On bad news an extra model call picks earlier moments that answer to it in other words (`api/steps/bearing.py`).
- English only (decided): no work on other languages.
- `[done]` Worry about somebody else has its own reply, instead of asking them whether they want to die.
- `[done]` Hindi support removed, crisis word patterns included (decided: English only). Family words used in English ("Amma", "dadi") and courtesy titles stay.
- `[done]` Lasting facts filed only as moments (16-17 of 24 kept): a second short read when a message states one and none was noted (`api/writers/lasting.py`), now 24 of 24.
- `[done]` A memory handed to a reply rests for a week unless the message is plainly about it (`api/steps/remembering.py`).
- `[done]` A message that set a reminder no longer also opens a follow-up.
- `[done]` A three-month conversation with one invented person: asking what their job is no longer reads as asking advice; past work and separation are kept as facts; two-word lines and described strangers are not remembered; "I don't know what to say to her" counts as asking.
- `[done]` A memory naming a day that has since gone by says so; a plain question about their own life ("am I still married?") is answered, not met with comfort or advice; "lately" is no longer searched for as a word.
- `[done]` A change told in passing ("new route from monday, days not nights", "we're in Pune now") retires the old fact and records the new one.
- `[done]` How they want to be spoken to ("when I'm stressed don't give me pep talks, just help me plan") is kept in their words.

## Four months through every layer (`python -m evals lifetime`)

- `[done]` Making up with someone already known counts when the note-taker names nobody.
- `[done]` "Better off if I wasn't here" is in the warning phrases, so it is no longer kept as a memory.
- `[done]` A promotion rewrites the job title and keeps the employer; the change step can reword a fact as well as end it.
- `[done]` A sister was refiled as "mother" from "acts like her mother".
- `[done]` A request for bullet points reaches the writer and is not teased; "no more bullets" is heeded.
- `[done]` An explanation on any subject is answered as one; asking how something of theirs went is not read as good news.
- `[done]` An outcome ("I failed it") points at the thing that was awaited, so recall says what it was about.
