"""What they want from this reply. The model decides; a small table of patterns answers only when it could not
(as a first resort it read "why does nobody like me?" as a request for information). Two things hold on every
path: "don't give me advice" always wins, and "tell me what to do" is never refused."""

from __future__ import annotations

import re
from typing import Optional

from backend.layer3_reasoning.schemas import (
    IntentClassification,
    IntentLabel,
    ModelReading,
    TopicDomain,
)

_RULES = [
    (r"(just need to vent|just want to vent|not looking for advice|just want to talk)", IntentLabel.VENTING),
    (r"^(what|where|when|who|how|why|which)\s.+\?$", IntentLabel.SEEKING_INFORMATION),
    (r"^(can|could) you\s(help|tell|show|suggest|recommend)", IntentLabel.SEEKING_ADVICE),
    (r"(wanted to let you know|turns out|by the way|btw|^update\b)", IntentLabel.PROVIDING_UPDATE),
]
_WANT_HELP = {IntentLabel.SEEKING_ADVICE.value, IntentLabel.PROBLEM_SOLVING.value, IntentLabel.DECISION_SUPPORT.value,
              IntentLabel.GOAL_SETTING.value}
_NO_ADVICE = ("don't give me advice", "dont give me advice", "no advice", "not looking for solutions",
              "not looking for advice", "just need to vent", "just want to vent", "just want to talk")
_ASKS = re.compile(
    r"(what (should|do|can|would) (i|you|u) (do(?! for (?:work|a living))|say|suggest|recommend|think)|should i\b|"
    r"tell me what to do|any (advice|suggestions?|ideas|tips)|how (do|should|can) i\b|"
    r"help me (decide|choose|figure|with)|don'?t know what to (say|tell) (to )?(her|him|them)|"
    r"what would you do|(give|need) (me )?(some )?advice)", re.IGNORECASE)
# What a small model mislabels although the wording is plain: (wording, what it is, the labels it may correct).
_EASY_TO_MISTAKE = {IntentLabel.CASUAL_CHAT.value, IntentLabel.THINKING_ALOUD.value, IntentLabel.SEEKING_INFORMATION.value,
                    IntentLabel.SEEKING_ADVICE.value}
_PLAINLY = (
    (re.compile(r"^\W*(?:(?:can|could|would) you |please )?(?:explain|define|compare)\b|\bdifference between\b", re.I),
     IntentLabel.SEEKING_INFORMATION, _EASY_TO_MISTAKE | {IntentLabel.SHARING_GOOD_NEWS.value}),
    (re.compile(r"\b(?:when i|if i|i) (?:think|look) back\b|\blooking back\b", re.I),
     IntentLabel.REQUESTING_REFLECTION, _EASY_TO_MISTAKE),
    (re.compile(r"\bi(?: want|'d like| would like| plan|'m planning) to\b.*\b(?:where|how) (?:do|should|can) i\b", re.I),
     IntentLabel.GOAL_SETTING, _EASY_TO_MISTAKE),
)
# Asked about herself, or to agree with them: neither asks what to do, whatever the model reads into it.
_NOT_A_REQUEST = re.compile(r"\b(?:do|are|did) (?:you|u) (?:\w+ )?(?:love|care|miss|like|real|the only)\b|"
                            r"\btell me (?:that )?i'?m right\b|"
                            r"\bwhat (?:do|did) i (?:do (?:for (?:work|a living)|before))\b", re.IGNORECASE)
# "am i still married?", "what shifts do i work now?": asked what she knows, not what to do or how they feel.
_ASKS_WHAT_SHE_KNOWS = re.compile(r"^\W*(?:(?:so|and|wait|hey) )?(?:am i still|how'?s my|how is my|what'?s my|what is my|"
                                  r"who'?s my|where (?:do|did) i|what (?:\w+ )?(?:do|did) i|"
                                  r"how (?:did|was) my)\b", re.IGNORECASE)
_LONG = 150                    # words: someone writing this much to be understood is not asking for a fix


def by_rule(message: str) -> str:
    return next((label.value for pattern, label in _RULES if re.search(pattern, message.lower())),
                IntentLabel.CASUAL_CHAT.value)


def _by_wording(message: str, label: str) -> str:
    text = message.replace("’", "'")
    return next((meant.value for wording, meant, mistaken in _PLAINLY
                 if label in mistaken and wording.search(text)), label)


def _would_rather_not(message: str, intent: str) -> bool:
    return (intent == IntentLabel.VENTING.value and "?" not in message
            or intent == IntentLabel.SEEKING_VALIDATION.value and len(message.split()) > _LONG)


def asks_what_she_knows(message: str) -> bool:
    text = message.replace("\u2019", "'")
    return _ASKS_WHAT_SHE_KNOWS.search(text) is not None and _ASKS.search(text) is None


def classify_intent(message: str, reading: Optional[ModelReading] = None) -> IntentClassification:
    label = _by_wording(message, reading.primary_intent if reading else by_rule(message))
    refused = any(phrase in message.lower().replace("’", "'") for phrase in _NO_ADVICE)
    asked = not refused and _ASKS.search(message) is not None
    no_advice = refused or (not asked and (_would_rather_not(message, label)
                                           or _NOT_A_REQUEST.search(message.replace("\u2019", "'")) is not None))
    knows = asks_what_she_knows(message)
    if knows:                                                # asking how it went is not sharing that it went well
        label = IntentLabel.SEEKING_INFORMATION.value
    return IntentClassification(
        primary_intent=label, prefers_no_advice=no_advice,
        needs_advice=asked or (not (no_advice or knows)
                               and (label in _WANT_HELP or bool(reading and reading.needs_advice))),
        topic_domain=reading.topic_domain if reading else TopicDomain.OTHER.value)
