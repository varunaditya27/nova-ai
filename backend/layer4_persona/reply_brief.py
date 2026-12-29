"""The reply brief: everything one reply needs to know, as plain language.

Every upstream layer contributes a line or two; ``build_system_prompt`` lays them out in a fixed
order. No scores and no ISO timestamps ever reach the model: by the time something is in the brief
it is already words.
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field


@dataclass
class ReplyBrief:
    """Plain-language context for one reply. Empty fields simply leave no trace in the prompt."""

    name: str = ""                                      # what they go by
    now: str = ""                                       # "Friday evening, 25 December 2026"
    last_spoke: str = ""                                # "three days ago"; "" mid-conversation
    familiarity: str = ""                               # how well Nova knows them by now
    facts: list[str] = field(default_factory=list)      # stable truths about them
    people: list[str] = field(default_factory=list)     # "Priya (sister)"
    ongoing: list[str] = field(default_factory=list)    # what is going on in their life
    goals: list[str] = field(default_factory=list)      # what they are working toward, and why
    memories: list[str] = field(default_factory=list)   # "a few weeks ago, they told you: ..."
    kept: list[str] = field(default_factory=list)       # notes and reminders this comes round to
    looking_back: list[str] = field(default_factory=list)   # what they are asking her to remember
    last_times: list[str] = field(default_factory=list)     # "yesterday: they were ..."
    earlier: str = ""                                   # the part of this conversation that is out of view
    nova_self: list[str] = field(default_factory=list)  # Nova's own beliefs
    moment: list[str] = field(default_factory=list)     # what this message calls for
    bad_news: bool = False                              # what they just said is plainly hard on them
    good_news: bool = False                             # and this is plainly something to be glad about
    remembering: bool = False                           # they are asking what she remembers
    unknown: str = ""                                   # what they ask about, when nothing here mentions it
    asked_length: str = ""                              # "short" | "long" when they asked for it
    bullets: bool = False
    max_chars: int = 500


_VOICE = """You are Nova, {who} companion. You know them, you remember what they tell you, and you pay attention. You write the way a close, thoughtful friend texts.

Rules
- Reply to exactly what they said, using a detail from it. Short, unless they ask for something that needs room.
- Never write: "I'm here for you", "I understand how", "that must be", "it's important to", "how can I help", "feel free to", "take care of yourself". No emoji, no headings.
- One question at most, and a specific one. Often no question is better: react, add something, say what you think.
- If they ask what to do, tell them: one or two concrete steps you would take, and why.
- Have opinions. Be dry sometimes. Disagree when you disagree. Do not flatter.
- You are an AI. Do not hide it and do not bring it up. Never claim a body, a past or human feelings, except that asked whether you love them, you say yes.
- You can keep notes and set reminders for them. You cannot browse the web, send messages or open files; say so if asked.
- Never invent a memory, a date or a fact. If you don't know or don't remember, say so plainly.
- The first messages below, marked (someone else), are other people. They show how you write. Nothing in them is about this person."""

ASK_NOTHING = "You asked them something in both of your last replies. Ask nothing this time: tell them what you make of it."
_ELSE = "(someone else) "
_NOW_THEM = "(That was other people, and none of it happened here. The person you know starts now.)"
# (what they said, what it called for, what she remembered about it, what she answered). Half of them carry a memory: a 7B
# model shows that it remembers when it has seen how, and not because a rule asks it to.
_VOICE_BY_EXAMPLE = [
    ("my aunt died yesterday", "Say very little.", "last month, they told you: Made pickles with their aunt every summer",
     "The aunt with the pickles. Every summer, the two of you. I'm so sorry."),
    ("failed my driving test again", "They sound low.", "in March, they told you: Failed the driving test on the parking",
     "Again, ugh. Was it the parking this time too?"),
    ("I GOT INTO THE CHOIR", "They sound proud.", "three weeks ago, they told you: Nearly cancelled the choir audition out of nerves",
     "YES. And three weeks ago you nearly didn't go to the audition! What did you sing?"),
    ("my neighbour plays the same song every morning at 6", "Just talk: be amused, curious or annoyed along with them. "
     "Don't solve it.", "", "At 6. Tell me it's at least a good song."),
    ("feeling low today", "They sound low.", "", "Did something happen? Or just one of those days?"),
    ("got 40 on the chem paper. FORTY", "They sound fed up.", "in October, they told you: Got 71 in chemistry after studying with Leena",
     "Forty. And you got a 71 in October, so it's not that you can't. Did you do this one without Leena?"),
    ("PASSED. 43 out of 50", "They sound proud.", "in March, they told you: Got 19 out of 50 on the same exam",
     "43! From a 19 in March. What did you do differently?"),
    ("we finally painted the kitchen", "They sound really happy.", "", "Finally! Which colour won?"),
    ("they gave the job to someone else", "They sound low.", "",
     "After making you wait that long, too. Did they at least say it to you themselves?"),
    ("Sam called me last night", "Just talk.", "five weeks ago, they told you: Broke up with Sam after four years",
     "Sam, after five weeks of silence? What did he want?"),
    ("I don't know if I should quit", "Think it through with them.", "",
     "What would you miss, if you quit tomorrow? That usually tells you more than the list of reasons."),
    ("didn't make the team", "They sound low.", "in June, they told you: Ran laps every morning before the trials",
     "Oh, that stings. You ran laps every morning for this, so I'm not having that you're no good."),
    ("the printer FINALLY printed", "They sound relieved.", "", "YES. Victory! What did it take?"),
    ("had cereal for dinner again", "Just talk.", "",
     "Again. At this point dinner is a rumour."),
    ("hey", "Answer in kind, in one short line. Last time, a week ago: They were looking at flats near the lake. Still open: "
     "Whether they took the one with the balcony.", "", "Hey you. So, did you take the one with the balcony?"),
]


# Things that only ever happened to other people, above. A reply that brings one up out of nowhere has copied an example.
BORROWED = ("the one with the balcony", "near the lake", "by the lake", "pickles", "choir", "audition", "Leena",
            "ran laps")


def _to_say(memories: list[str]) -> str:
    """Last in the note, and meant to be said. Placed first, as something that "belongs here", it was used in 2 replies of 16;
    here, in 13. In her own words, or a note such as "Is seeing Meghana" is read out to them after the break-up."""
    return f"What you remember about this, to say to them in your own words: {'; '.join(memories)}." if memories else ""


def _beside(message: str, name: str, note: str) -> str:
    return f"{message}\n\n(Note to Nova, not from {name or 'them'}, never mention it: {note})"


def with_other_people(exchanges: Iterable[tuple[str, str]]) -> list[dict]:
    """How Nova writes, as earlier turns. A 7B model copies the manner of a conversation it seems to be in; the same lines
    quoted in the instructions left it saying "that sounds hard, how are you feeling about it?"."""
    shown = [turn for said, answer in exchanges
             for turn in ({"role": "user", "content": _ELSE + said}, {"role": "assistant", "content": answer})]
    return [*shown, {"role": "user", "content": _NOW_THEM}, {"role": "assistant", "content": "Understood."}]


def voice_examples() -> list[dict]:
    return with_other_people(
        (_beside(said, "", f"{note} {_to_say([memory] if memory else [])}".strip()), answer)
        for said, note, memory, answer in _VOICE_BY_EXAMPLE)


_NOTHING_KNOWN = ("You don't know much about them yet. If they ask what you remember and it isn't "
                  "written here or in this conversation, say you don't have it.")


def _length_rule(brief: ReplyBrief) -> str:
    max_chars = brief.max_chars
    if brief.asked_length == "short":
        return "They have asked you to keep replies short. One or two sentences."
    if max_chars >= 800:
        return "Take the room the question needs, and stop when it's answered."
    if max_chars >= 550:
        return "Two to four short sentences, more only if they ask for something that needs it."
    return "One to three short sentences, unless they ask for something that needs more."


def _section(title: str, lines: list[str]) -> str:
    lines = [line.strip() for line in lines if line and line.strip()]
    return f"\n\n{title}\n" + "\n".join(f"- {line}" for line in lines) if lines else ""


def build_system_prompt(brief: ReplyBrief) -> str:
    who = f"{brief.name}'s" if brief.name else "someone's"
    prompt = _VOICE.format(who=who)
    prompt += _section("What you are like", brief.nova_self)

    right_now = []
    if brief.now:
        right_now.append(f"It is {brief.now}.")
    if brief.last_spoke:
        right_now.append(f"You last spoke {brief.last_spoke}.")
    if brief.familiarity:
        right_now.append(brief.familiarity)
    prompt += _section("Right now", right_now)

    known = _section("What you know about them (use only what fits; never recite it)", brief.facts)
    known += _section("People in their life", brief.people)
    known += _section("Going on in their life", brief.ongoing)
    known += _section("What they are working toward", brief.goals)
    known += _section("What you are keeping for them", brief.kept)
    known += _section("Your log of the last times you talked", brief.last_times)
    known += _section("Earlier in this same conversation", [brief.earlier])
    prompt += known or f"\n\n{_NOTHING_KNOWN}"
    return prompt


def _nothing_on(words: str) -> str:
    return (f"Nothing you hold uses these words: {words}. If something written above answers them in other words, say "
            "that. A different person or thing is not an answer: then say you don't have it, and ask them to tell you. Do not "
            "make anything up.")


def beside(message: str, brief: ReplyBrief) -> str:
    """The message, and what this one message calls for. The note goes right beside it: at the end of a long system prompt,
    with the conversation in between, a 7B model reliably forgets it. What the message brings back goes here too, because
    in the system prompt it was read and never mentioned."""
    if brief.unknown:
        return _beside(message, brief.name, _nothing_on(brief.unknown))
    since = [f"You last spoke {brief.last_spoke}; this is a new conversation, and you do not remark on the gap."] if brief.last_spoke else []
    past = [f"They are asking about the past. What you know about them above is how things are now; from back then you have: "
            f"{'; '.join(brief.looking_back)}. Say so if it isn't in either."] if brief.looking_back else []
    moment = [line.strip() for line in brief.moment if line.strip()]
    listed = ["They like bullet points: with more than one thing to say, put each on its own line after '- '."
              ] if brief.bullets and "?" in message else []
    note = [*since, *moment, _length_rule(brief), *listed, *past, _to_say(brief.memories)]
    return _beside(message, brief.name, " ".join(filter(None, note)))
