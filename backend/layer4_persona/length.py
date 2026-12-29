"""How long a reply should be: the kind of moment, the hour, how they have been, and how they write themselves."""

from __future__ import annotations

from backend.layer3_reasoning.schemas import BackgroundEmotionalState, BESLabel, ConversationMode

_BY_MODE = {
    ConversationMode.EMOTIONAL_SUPPORT.value: 600, ConversationMode.CELEBRATION.value: 400,
    ConversationMode.TECHNICAL_DISCUSSION.value: 1200, ConversationMode.GOAL_PLANNING.value: 900,
    ConversationMode.SOCIAL_COACHING.value: 800, ConversationMode.LIFE_REVIEW.value: 1000,
    ConversationMode.CASUAL.value: 500,
}
_BAD_STRETCH = {BESLabel.SIGNIFICANT_NEGATIVE_DRIFT.value, BESLabel.DETERIORATING.value}
_LEAST = 200


def reply_length(mode: str, part_of_day: str, background: BackgroundEmotionalState, their_length: float) -> int:
    """Characters to aim for. ``their_length``: how long their own messages run, 0 to 1."""
    room = _BY_MODE.get(mode, 500)
    if part_of_day == "late_night":
        room -= 200
    if background.bes_label in _BAD_STRETCH:
        room -= 200
    if their_length >= 0.7:
        room += 200
    elif their_length <= 0.3:
        room -= 150
    return max(_LEAST, room)
