"""What the Keeper does not take the model's word for."""

from __future__ import annotations

import re

from .keeper_prompt import example_notes

# Acknowledgements carry nothing to keep; skipping them saves a model call on the shortest turns.
_NOTHING = re.compile(r"^\W*((ok(ay)?|k|kk|ya+|yea?h?|yep|no+|nope|haha+|lol|hmm+|thanks?( you)?|thx|hi+|hey+|"
                      r"hello|bye|good ?(night|morning|evening)|gn|gm|cool|nice|sure|true|same|wow|haan?|"
                      r"accha|theek hai|nova)\W*){1,3}$", re.IGNORECASE)


_NAME = re.compile(r"\b(i'?m|i am|my name is|my name'?s|call me|mera naam|this is) [a-z]{2,}", re.IGNORECASE)


def introduces_themself(message: str) -> bool:
    """A cheap same-turn check, so onboarding never asks for a name in reply to being given one."""
    return bool(_NAME.search(message.replace("’", "'")))


def own_name(name: str, message: str, before: str) -> str:
    """The name, if they said it is theirs. "Thinking of calling it Chirag" is not that, and once believed it named them
    in every note."""
    first = re.escape(name.split()[0]) if name.split() else ""
    said = rf"\b(i'?m|i am|this is|call me|(my )?name('?s| is)?|naam( hai)?) (just |actually )?{first}\b|\b{first} here\b"
    asked = re.search(r"\b(call you|your name)\b[^\n]*\Z", before.rsplit("\nThem:", 1)[0], re.IGNORECASE)
    if first and (re.search(said, message.replace("\u2019", "'"), re.IGNORECASE)
                  or asked and re.search(rf"\b{first}\b", message, re.IGNORECASE)):
        return name
    return ""


def worth_reading(message: str) -> bool:
    return bool(message.strip()) and not _NOTHING.match(message)


def stems(text: str) -> set[str]:
    return {w[:4] for w in re.findall(r"\w{4,}", (text or "").lower())}


def closes(entry: dict, item_text: str, message: str) -> bool:
    """Whether the message really closes ``item_text``. Models over-report closure, so the quote has
    to be the user's own words and the message has to mention the thing by name."""
    quote = re.findall(r"\w+", str(entry.get("quote") or "").lower())
    spoken = set(re.findall(r"\w+", message.lower()))
    return (len(quote) >= 2 and sum(w in spoken for w in quote) >= 0.75 * len(quote)
            and bool(stems(message) & stems(item_text)))


# "Is 7B enough for a chatbot?" asks about the world. It is not an interest in chatbots.
ABOUT_THEM = re.compile(r"\b(i|i'?m|i'?ve|i'?d|me|my|mine|we|our|us|mera|meri|main|mujhe)\b", re.IGNORECASE)
ABOUT_NOVA = re.compile(r"\b(new to|using|trying|talking to) (nova|the app)\b", re.IGNORECASE)
# "Studies in Mysuru, lives in the hostel": as one sentence, moving out of the hostel would change neither or both.
TWO_FACTS = re.compile(r"(?:,(?: and)?| and|;) (?=(?:lives?|living|works?|working|stud(?:ies|ying)|is allergic)\b)",
                       re.IGNORECASE)
HYPOTHETICAL = re.compile(r"\bif (i|we)('?d| ever| win| won| were| had| become| became)\b", re.IGNORECASE)
# Words that prove nothing about where a sentence came from.
_ANY_LIFE = {"work", "live", "stud", "have", "give", "want", "being", "when"}
_ALIKE = 0.6


def _out_of_an_example(text: str, heard: set[str]) -> bool:
    """"Works at a bakery" is in the worked examples, and with little to go on a 7B model once kept it as true of the person
    it was reading. It counts only when they said something of the sort themselves."""
    words = stems(text)
    copied = any(len(words & shown) >= _ALIKE * len(words | shown) for shown in map(stems, example_notes()))
    return len(words) > 1 and copied and not (words - _ANY_LIFE) & heard


def without_examples(value, heard: set[str]):
    """The model's notes, minus the ones that belong to the people in the examples."""
    if isinstance(value, str):
        return "" if _out_of_an_example(value, heard) else value
    if isinstance(value, list):
        return [kept for v in value if (kept := without_examples(v, heard))]
    if isinstance(value, dict):
        return {} if any(isinstance(v, str) and _out_of_an_example(v, heard) for v in value.values()) else value
    return value
