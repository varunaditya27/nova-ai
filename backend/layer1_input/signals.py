"""How a message was written, before a word of it is read.

A reply at four in the morning, a long draft cut to two words, two words from someone who writes paragraphs:
none of it proves anything, and together it is a reason to doubt an "I'm fine". ``vulnerability`` is one number
for Layer 3, which weighs the words with it; it is never shown and never in a prompt. ``worth_noticing`` is the
part a friend would notice too, in words."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional

# How likely someone writing at this hour is to be having a hard time of it.
_BY_HOUR = {"late_night": 0.75, "early_morning": 0.80, "morning": 0.20, "afternoon": 0.25, "evening": 0.40, "night": 0.55}
# (seconds before they began typing, weight): at once, soon, after a while, after minutes. Longer is a pause.
_BY_DELAY = ((3, 0.15), (15, 0.05), (60, 0.0), (300, 0.025), (1200, 0.05))
_A_REAL_DRAFT = 60            # characters; less is a typo or a change of mind, not something held back
_MIN_SITTINGS = 5              # before this, nothing is unusual for them
_RARE_HOUR = 0.05              # share of their messages written in this part of the day
_LONG_GAP = 2.5                # times their usual gap between sittings
_SMALL_HOURS = {"late_night", "early_morning"}
_HOUR_SHARE, _WRITING_SHARE, _UNUSUAL = 0.3, 0.7, 0.08


@dataclass(frozen=True)
class Typing:
    """What the browser noticed while they wrote."""
    started_at: Optional[datetime] = None
    longest_draft: int = 0     # characters, at its longest, before they cut it down


@dataclass(frozen=True)
class Rhythm:
    """How this person usually writes, read off the message log."""
    sittings: int = 0
    usual_gap_days: float = 0.0
    longest_gap_days: float = 0.0
    median_length: Optional[float] = None
    parts_of_day: Mapping[str, float] = field(default_factory=dict)      # share of their messages in each


def _delay_weight(asked_at: Optional[datetime], began_at: datetime) -> float:
    if asked_at is None:
        return 0.0
    seconds = max(0.0, (began_at - asked_at).total_seconds())
    return next((weight for limit, weight in _BY_DELAY if seconds < limit), 0.0)


def _length_weight(length: int, usual: Optional[float]) -> float:
    """Pouring it out, or two words from someone who usually says more."""
    if not usual:
        return 0.0
    ratio = length / usual
    if ratio > 4.0:
        return 0.25 * min((ratio - 4.0) / 4.0, 1.0)
    return 0.20 if ratio < 0.2 else 0.0


def held_back(message: str, typing: Typing) -> bool:
    """They wrote much more than this and deleted it."""
    return typing.longest_draft >= _A_REAL_DRAFT and len(message) < typing.longest_draft / 2


def longest_silence(rhythm: Rhythm, gap_days: float) -> bool:
    return (rhythm.sittings >= _MIN_SITTINGS and 0 < rhythm.usual_gap_days * _LONG_GAP < gap_days
            and gap_days > rhythm.longest_gap_days)


def rare_hour(rhythm: Rhythm, part_of_day: str) -> bool:
    return (rhythm.sittings >= _MIN_SITTINGS and bool(rhythm.parts_of_day)
            and rhythm.parts_of_day.get(part_of_day, 0.0) < _RARE_HOUR)


def worth_noticing(message: str, typing: Typing, rhythm: Rhythm, *, part_of_day: str, gap_days: float = 0.0,
                   opened_it: bool = False) -> str:
    """What a friend would notice about when and how this came, as guidance for the reply. Usually nothing."""
    if opened_it and longest_silence(rhythm, gap_days):
        return "It's the longest you two have ever gone without talking. Be glad they're back; don't make them explain it."
    if opened_it and part_of_day in _SMALL_HOURS and rare_hour(rhythm, part_of_day):
        return "They are hardly ever up at this hour. You could gently wonder what's keeping them awake."
    if held_back(message, typing):
        return "They may have more to say than this. Leave room for it, and don't press."
    return ""


def vulnerability(message: str, typing: Typing, rhythm: Rhythm, *, part_of_day: str, received_at: datetime,
                  last_reply_at: Optional[datetime] = None, gap_days: float = 0.0,
                  opened_it: bool = False) -> float:
    """0 to 1: how much the way this was written suggests a hard time. ``last_reply_at``: Nova's last message in
    this sitting. ``opened_it``: they started this sitting themselves."""
    written = (_delay_weight(last_reply_at, typing.started_at or received_at)
               + (0.20 if held_back(message, typing) else 0.0)
               + _length_weight(len(message), rhythm.median_length)
               + (0.10 if opened_it else 0.0))
    unusual = _UNUSUAL if longest_silence(rhythm, gap_days) or rare_hour(rhythm, part_of_day) else 0.0
    return min(1.0, _HOUR_SHARE * _BY_HOUR[part_of_day] + _WRITING_SHARE * written + unusual)
