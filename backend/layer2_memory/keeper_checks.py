"""What the Keeper does not take the model's word for."""

from __future__ import annotations

import re

from .keeper_prompt import example_notes

# Acknowledgements carry nothing to keep; skipping them saves a model call on the shortest turns.
_NOTHING = re.compile(r"^\W*((ok(ay)?|k|kk|ya+|yea?h?|yep|no+|nope|haha+|lol|hmm+|thanks?( you)?|thx|hi+|hey+|"
                      r"hello|bye|good ?(night|morning|evening)|gn|gm|cool|nice|sure|true|same|wow|"
                      r"nova|(that|this|it)( really)? help(s|ed)( a lot)?)\W*){1,3}$", re.IGNORECASE)


_NAME = re.compile(r"\b(i'?m|i am|my name is|my name'?s|call me|this is) [a-z]{2,}", re.IGNORECASE)


# "what's my brother's name?" is a question for Nova. Read for news, her answer came back as theirs.
_ASKING = re.compile(r"^\W*(?:(?:so|and|wait|hey|ok)\W+)*"
                     r"(?:what|which|who|where|when|do|does|did|am|is|are|was|have|has|how (?:was|is))\b[^.!\n]*\?\s*$",
                     re.IGNORECASE)
# What helps or upsets them is only noted when they say so: "remind me to take the laundry out" is not a thing that helps.
_SAYS_WHAT_HELPS = re.compile(r"\b(help(?:s|ed)?|hate[sd]?|annoy\w*|can'?t stand|don'?t|dont|do not|never|stop|pls|please|"
                              r"prefer|rather|one more person|i swear|just listen|"
                              r"calms?|feel better|works for me|like it when)\b", re.IGNORECASE)
_A_PLEA = re.compile(r"^\W*(?:(?:and|also|pls|please)\W+)*(?:don'?t|do not|never|stop) (?:\w+ )?"
                     r"(?:tell|telling|say|saying|ask|asking|bring|bringing) ", re.IGNORECASE)


def only_asking(message: str) -> bool:
    return bool(_ASKING.match(message.replace("\u2019", "'")))


def says_what_helps(message: str) -> bool:
    return bool(_SAYS_WHAT_HELPS.search(message.replace("\u2019", "'"))) and not HYPOTHETICAL.search(message)


def a_request_about_talking(message: str) -> bool:
    """"don't tell me i did my best" kept as a moment came out as "they felt they did their best"."""
    return bool(_A_PLEA.match(message.replace("\u2019", "'")))


_NAMED = re.compile(r"\bname is (\w+)", re.IGNORECASE)
_HATES_WHEN = re.compile(r"\bi (?:really )?hate (?:it )?when (?:people|you|someone)\b", re.IGNORECASE)

# "when i'm stressed don't give me pep talks", "please don't send me quotes": how to be with them, from now on.
_HOW_TO_BE = re.compile(r"\bwhen i(?:'?m| am| get| feel) [^.?!]{0,40}?(?<!\bi )\b(?:don'?t|do not|just|please) "
                        r"(?:give|send|tell|ask|help|let|lecture|listen|make)\b|"
                        r"^\W*(?:(?:and|also|pls|please) )*(?:don'?t|do not|never|stop) "
                        r"(?:giv(?!(?:e|ing) up)|send|lectur|sugar.?coat)",
                        re.IGNORECASE)


def name_in(facts: list[str]) -> str:
    """The model sometimes files "Name is Ananya" as one more fact and leaves the name itself empty."""
    return next((m[1] for f in facts if (m := _NAMED.search(f)) and f.lower().startswith(("name", "my name"))), "")


def introduced(names: list[str], message: str) -> str:
    """"i'm nina, sous chef": filed as a person or a fact, the name itself left empty."""
    return next((n for n in names if re.search(rf"\b(?:i'?m|i am|my name is|call me) {re.escape(n)}\b(?!['’]s)",
                                               message, re.IGNORECASE)), "")


def asked_of_nova(message: str) -> list[str]:
    """"don't tell me i did my best" is kept in their words when the model notes nothing: she must not say it next week."""
    said = message.replace("\u2019", "'")
    if a_request_about_talking(message) or _HATES_WHEN.search(said) or _HOW_TO_BE.search(said):
        return [f'They said: "{message.strip()[:200]}"']
    return []


def introduces_themself(message: str) -> bool:
    """A cheap same-turn check, so onboarding never asks for a name in reply to being given one."""
    return bool(_NAME.search(message.replace("’", "'")))


def own_name(name: str, message: str, before: str) -> str:
    """The name, if they said it is theirs. "Thinking of calling it Chirag" is not that, and once believed it named them
    in every note."""
    first = re.escape(name.split()[0]) if name.split() else ""
    said = rf"\b(i'?m|i am|this is|call me|(my )?name('?s| is)?) (just |actually )?{first}\b|\b{first} here\b"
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
ABOUT_THEM = re.compile(r"\b(i|i'?m|i'?ve|i'?d|me|my|mine|we|our|us)\b", re.IGNORECASE)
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
