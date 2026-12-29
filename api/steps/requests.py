"""Messages that ask one plain thing of her, whatever mood was read into them. What they call for replaces the rest."""
from __future__ import annotations

import re

from backend.layer3_reasoning.intent_classifier import asks_what_she_knows
from backend.layer9_output import classify_format_feedback

_FORGET = re.compile(r"^\W*(?:(?:please|pls|can you|could you|you know what|actually),? )*(?:forget|erase|delete) "
                     r"(?:what i (?:said|told)|that i |about |everything i )", re.IGNORECASE)
_WRONG = re.compile(r"^\W*(?:no\W+)?(?:(?:that'?s|that is|you'?re|you are|you got (?:that|it)) (?:not right|wrong)\b)",
                    re.IGNORECASE)
_JUST_A_FEW = 12             # words; longer, and how to write is only part of what they said


def plain_request(message: str) -> list[str]:
    if _WRONG.match(message.replace("\u2019", "'")):
        return ["They say you got that wrong. Own it in a few words and ask what it should be. Nothing else."]
    if asks_what_she_knows(message):
        return ["A question about their own life. Answer it first, from what is above; if it isn't there, say so."]
    if _FORGET.match(message):
        return ["They want something forgotten. You cannot erase it from a message: say they can, with Forget under "
                "the message where they said it, or on the Memory page. One or two sentences."]
    if classify_format_feedback(message) and "?" not in message and len(message.split()) <= _JUST_A_FEW:
        return ["They are telling you how to write. Say okay in a few words, without teasing."]
    return []
