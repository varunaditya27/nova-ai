"""How they like to talk, learned from how they write and said to the writing model in words.

Habits move slowly, so one odd message never swings Nova's manner. What they ask for outright ("stop asking me
questions") counts at once. Kidding, bluntness and shop talk are read off their recent messages each time, because
they are there or they are not."""

from __future__ import annotations

import re
from collections.abc import Sequence

from backend.layer4_persona.relationship import RelationshipState

_PACE = 0.2
_CASUAL = re.compile(r"\b(lol|lmao|u|ur|gonna|wanna|gotta|yeah|nah|hey|sup|dunno|kinda|omg|cuz|tbh|imma|yaar|bro)\b", re.I)
_FORMAL = re.compile(r"\b(however|regarding|therefore|furthermore|kindly|shall|regards|sincerely|moreover)\b", re.I)
_WANTS_ADVICE = re.compile(
    r"\b(should i|what do you think|any (tips|advice|ideas)|how (do|should) i|recommend|suggest)\b", re.I)
# Said to Nova, not reported: "my mother won't stop asking me about marriage" is about someone else.
_TO_NOVA = r"(?:^|[.,!?]\s*)(?:please |nova,? |can you |could you )*"
_NO_ADVICE = re.compile(_TO_NOVA + r"(?:don'?t|stop) (?:give |giving )me (?:advice|tips|suggestions|solutions)\b"
                        r"|\bi didn'?t ask (?:you )?for (?:advice|tips|solutions)\b", re.I)
_NO_QUESTIONS = re.compile(_TO_NOVA + r"(?:stop|quit) asking (?:me )?(?:so many |all these )?questions\b"
                           r"|\byou ask (?:so|too) many questions\b", re.I)
_TOLD = 0.1                     # where being told outright puts it
_LINE = 0.35                    # below this it shows in how Nova talks

_ENOUGH = 5                     # messages before saying anything about them
_OFTEN = 0.15
_JOKES = re.compile(r"\b(lol|lmao|haha+|hehe+|rofl|jk)\b|[😂🤣😆😄😜]", re.I)
_BLUNT = re.compile(r"\b(just tell me|be direct|straight up|to the point|tl;?dr|bottom line|don'?t sugarcoat)\b", re.I)
_TECHNICAL = re.compile(
    r"\b(algorithm|api|database|function|compile[rd]?|debug|server|backend|frontend|recursion|complexity|stack|latency|"
    r"schema|regex|theorem|derivative|integral|circuit|kernel)\b", re.I)


def _towards(current: float, target: float) -> float:
    return round((1 - _PACE) * current + _PACE * target, 4)


def _warm_to(current: float) -> float:
    """More open than before; barely, when they have told Nova outright to hold back."""
    return _towards(current, 0.85) if current >= _LINE else current + 0.01


def learn_communication_style(state: RelationshipState, message: str) -> None:
    text = (message or "").replace("’", "'").strip()
    if not text:
        return
    length = 0.2 if len(text) < 60 else 0.8 if len(text) > 220 else 0.5
    state.response_length_preference = _towards(state.response_length_preference, length)
    casual, formal = bool(_CASUAL.search(text)), bool(_FORMAL.search(text))
    if casual != formal:
        state.formality_preference = _towards(state.formality_preference, 0.2 if casual else 0.8)
    if _NO_QUESTIONS.search(text):
        state.question_tolerance = _TOLD
    elif "?" in text:
        state.question_tolerance = _warm_to(state.question_tolerance)
    if _NO_ADVICE.search(text):
        state.unsolicited_advice_tolerance = _TOLD
    elif _WANTS_ADVICE.search(text):
        state.unsolicited_advice_tolerance = _warm_to(state.unsolicited_advice_tolerance)


def _off_the_page(said: Sequence[str]) -> list[str]:
    if len(said) < _ENOUGH:
        return []

    def often(pattern) -> bool:
        return sum(bool(pattern.search(m)) for m in said) / len(said) >= _OFTEN

    bits = []
    if often(_JOKES):
        bits.append("they kid around, so you can too")
    if any(_BLUNT.search(m) for m in said):
        bits.append("they want it straight, not cushioned")
    if often(_TECHNICAL):
        bits.append("they work with technical things, so use the real terms")
    return bits


def how_they_talk(state: RelationshipState, said: Sequence[str] = ()) -> str:
    """One line for the brief; empty until something is clear. ``said``: their recent messages."""
    bits = _off_the_page(said)
    if state.response_length_preference < _LINE:
        bits.append("they write briefly, so keep it short")
    elif state.response_length_preference > 0.65:
        bits.append("they write at length, so a fuller reply fits")
    if state.formality_preference < _LINE:
        bits.append("they write casually; match it")
    elif state.formality_preference > 0.65:
        bits.append("they write formally; match it")
    if state.question_tolerance < _LINE:
        bits.append("they told you to ask fewer questions, so mostly don't")
    if state.unsolicited_advice_tolerance < _LINE:
        bits.append("they told you they don't want advice unless they ask")
    elif state.unsolicited_advice_tolerance > 0.65:
        bits.append("they like a concrete suggestion")
    return f"How they like to talk: {'; '.join(bits)}." if bits else ""
