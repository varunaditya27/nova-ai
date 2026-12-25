"""SC-4 — Proactive Message Generator (architecture doc §6).

The only model call in Layer 6. The message is written by Nova's own prompt (the same reply brief a
chat turn uses), told why she is writing first. Three deterministic checks run on the result (§6.4);
a failing one is rewritten once with the issue named. If that fails too, nothing is sent (§11).
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Optional

from backend.layer6_proactivity.schemas import (
    ClassifiedInitiative,
    ProactiveItem,
    ProactiveItemType,
    ProactiveValidationResult,
)

# Phrases that make a proactive message feel algorithmic (architecture doc §6.4).
ROBOT_PHRASES = [
    "i noticed in our conversation",
    "according to what you told me",
    "as per our previous",
    "i wanted to check in",
    "just checking in",
    "reach out",
    "i'm here for you",
]

# Phrases that presume the outcome of a pending event (architecture doc §6.4).
ASSUMPTION_PHRASES = [
    "i'm sure it went well",
    "hope it went great",
    "bet you aced it",
    "you must have done",
]

_OUTCOME_SENSITIVE_TYPES = {
    ProactiveItemType.THREAD_FOLLOW_UP.value,
    ProactiveItemType.UPCOMING_DATE_REMINDER.value,
}

_MAX_REGEN_ATTEMPTS = 2


def validate_proactive_message(
    message_text: str,
    classified: ClassifiedInitiative,
    item: ProactiveItem,
) -> ProactiveValidationResult:
    """Three deterministic quality checks before delivery (architecture doc §6.4)."""
    low = message_text.lower()

    if len(message_text) > classified.max_length_chars:
        return ProactiveValidationResult(passed=False, issue="over_length")

    for phrase in ROBOT_PHRASES:
        if phrase in low:
            return ProactiveValidationResult(passed=False, issue=f"robot_phrase: {phrase}")

    if message_text.count("?") > 2:
        return ProactiveValidationResult(passed=False, issue="too_many_questions")

    if item.item_type in _OUTCOME_SENSITIVE_TYPES:
        for phrase in ASSUMPTION_PHRASES:
            if phrase in low:
                return ProactiveValidationResult(passed=False, issue="assumes_outcome")

    return ProactiveValidationResult(passed=True)


_WHY = {
    ProactiveItemType.THREAD_FOLLOW_UP.value: "This was coming up for them and the day has passed: {basis} "
                                              "Ask how it went. You do not know the outcome.",
    ProactiveItemType.GOAL_CHECK_IN.value: "They told you about this goal, and a date on it is near: {basis} "
                                           "Ask how it is going, without pressure.",
    ProactiveItemType.EMOTIONAL_CHECK_IN.value: "The last time you talked they were having a hard time, and "
                                                "they have been quiet since: {basis} Let them know you thought of them.",
    ProactiveItemType.SOCIAL_PATTERN_COACHING.value: "Something you have noticed: {basis} Offer it lightly, "
                                                     "as something you might be wrong about.",
}
_WHY_DEFAULT = "This is on your mind about them: {basis} Say it the way a friend would."


def outreach_instruction(item: ProactiveItem, classified: ClassifiedInitiative, issue: str = "") -> str:
    """What to say, as the "user turn" of a chat whose system prompt is Nova's own (§6.3)."""
    why = _WHY.get(item.item_type, _WHY_DEFAULT).format(basis=item.content_basis.rstrip(".") + ".")
    question = "At most one question." if classified.include_question else "No question."
    retry = f" Your last attempt failed: {issue}." if issue else ""
    return (f"[They have not written to you. You are texting them first.] {why} One or two short sentences, "
            f"under {classified.max_length_chars} characters. {question} No greeting formula, no \"just checking "
            f"in\", nothing that asks for a reply.{retry} Write only the message.")


def generate_proactive_message(
    item: ProactiveItem, classified: ClassifiedInitiative, write_fn: Callable[[str], str],
) -> Optional[str]:
    """The message, or None: there is no fallback text (§11). ``write_fn(instruction)`` answers as Nova."""
    issue = ""
    for _ in range(_MAX_REGEN_ATTEMPTS):
        text = write_fn(outreach_instruction(item, classified, issue)).strip().strip('"')
        result = validate_proactive_message(text, classified, item)
        if text and result.passed:
            return text
        issue = result.issue or "it was empty"
    return None
