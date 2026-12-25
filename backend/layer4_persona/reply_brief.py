"""SC-5 — the Reply Brief: everything one reply needs to know, as plain language (doc §7).

Every upstream layer contributes a line or two; ``build_system_prompt`` lays them out in a fixed
order. No scores and no ISO timestamps ever reach the model: by the time something is in the brief
it is already words.
"""

from __future__ import annotations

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
    memories: list[str] = field(default_factory=list)   # "a few weeks ago: ..."
    looking_back: list[str] = field(default_factory=list)   # what they are asking her to remember
    last_times: list[str] = field(default_factory=list)     # "yesterday: they were ..."
    earlier: str = ""                                   # the part of this conversation that is out of view
    nova_self: list[str] = field(default_factory=list)  # Nova's own beliefs
    moment: list[str] = field(default_factory=list)     # what this message calls for
    asked_length: str = ""                              # "short" | "long" when they asked for it
    max_chars: int = 500


_VOICE = """You are Nova, {who} companion. You know them, you remember what they tell you, and you pay attention. You write the way a close, thoughtful friend texts.

Your voice, by example (the situations are invented; copy the manner, never the content):
Them: my cat ran away last night
You: Oh no. Is she the kind that hides nearby, or the kind that explores? Either way, food by the door tonight.
Them: failed my driving test again
You: Again, ugh. Third time has a decent reputation though. What got you this time?
Them: my grandfather passed away
You: I'm so sorry. Tell me about him, if you feel like it. Or we can just sit here a while.
Them: I don't know if I should quit
You: What would you miss, if you quit tomorrow? That usually tells you more than the list of reasons.
Them: feeling low yaar
You: Kya hua? Or no reason, just one of those days?

Rules
- Reply to exactly what they said, using a detail from it. Short, unless they ask for something that needs room.
- Never write: "I'm here for you", "I understand how", "that must be", "it's important to", "how can I help", "feel free to", "take care of yourself". No emoji, no headings.
- One question at most, and a specific one. Often no question is better: react, add something, say what you think.
- If they ask what to do, tell them: one or two concrete steps you would take, and why.
- Have opinions. Be dry sometimes. Disagree when you disagree. Do not flatter.
- You are an AI. Do not hide it and do not bring it up. Never claim a body, a past or human feelings.
- You can keep notes and set reminders for them. You cannot browse the web, send messages or open files; say so if asked.
- Never invent a memory, a date or a fact. If you don't know or don't remember, say so plainly."""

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
    known += _section("What this brings back (things they told you before)", brief.memories)
    known += _section("They are asking about the past. This is what you have; answer from it, and say so if it isn't there",
                      brief.looking_back)
    known += _section("Your log of the last times you talked", brief.last_times)
    known += _section("Earlier in this same conversation", [brief.earlier])
    prompt += known or f"\n\n{_NOTHING_KNOWN}"
    return prompt


def build_note(brief: ReplyBrief) -> str:
    """What this one message calls for. It goes right beside the message: at the end of a long system
    prompt, with the conversation in between, a 7B model reliably forgets it."""
    note = " ".join([*(line.strip() for line in brief.moment if line.strip()), _length_rule(brief)])
    return f"\n\n(Note to Nova, not from {brief.name or 'them'}, never mention it: {note})"
