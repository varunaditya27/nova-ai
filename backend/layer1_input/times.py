"""Time, the way a person has it: a part of the day, and "yesterday" instead of a timestamp."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime, timedelta

# (first hour, name), latest first. Before three it is still late at night.
_PARTS = ((23, "late_night"), (21, "night"), (17, "evening"), (12, "afternoon"), (6, "morning"), (3, "early_morning"),
          (0, "late_night"))


def part_of_day(local_hour: int) -> str:
    return next(name for start, name in _PARTS if local_hour >= start)


_COUNTS = ("", "a", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "eleven")


def _time_words(then: datetime, now: datetime) -> str:
    """Both local. Days are calendar days: thirty hours ago is "yesterday", not "a couple of days ago"."""
    if (now - then).total_seconds() < 1800:            # or ahead of the clock
        return "a moment ago"
    days = (now.date() - then.date()).days
    if days <= 1:
        return ("earlier today", "yesterday")[days]
    if days < 7:
        return f"on {then:%A}"
    if days < 12:
        return "about a week ago"
    if days < 45:
        weeks = round(days / 7)
        return f"{_COUNTS[weeks]} weeks ago" if weeks < 5 else "about a month ago"
    months = (now.year - then.year) * 12 + now.month - then.month
    if months < 12:
        return f"{_COUNTS[max(months, 2)]} months ago, in {then:%B}" if months > 1 else f"last month, in {then:%B}"
    years = months // 12
    return f"{'a year' if years == 1 else f'{years} years'} ago, in {then:%B %Y}"


def make_fuzzy_labeler(now: datetime, timezone_offset_hours: float = 0.0) -> Callable[[datetime], str]:
    """Turns stored UTC moments into how a person would say it. The model never sees a timestamp; this is the only
    way time reaches it. ``now`` is fixed, so one turn uses one present."""
    offset = timedelta(hours=timezone_offset_hours)
    return lambda then: _time_words(then + offset, now + offset)
