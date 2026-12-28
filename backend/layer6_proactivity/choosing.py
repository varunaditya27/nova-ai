"""Whether to write, and about what. The answer is nearly always "not now"."""

from __future__ import annotations

import re
from collections.abc import Iterable
from datetime import datetime, timedelta

from backend.layer3_reasoning import BESLabel
from backend.layer6_proactivity.schemas import ItemStatus, ProactiveItem, ProactiveItemType, Timing

_Kind = ProactiveItemType
GAP = "min_gap_not_met"                     # the one hold that something heavy does not wait out
_WORTH = {
    _Kind.EMOTIONAL_CHECK_IN.value: 0.85, _Kind.THREAD_FOLLOW_UP.value: 0.80, _Kind.UPCOMING_DATE_REMINDER.value: 0.78,
    _Kind.GOAL_CHECK_IN.value: 0.72, _Kind.RETROSPECTIVE_REFLECTION.value: 0.60, _Kind.SILENCE_BREAK.value: 0.55,
    _Kind.BEHAVIORAL_PATTERN_SURFACING.value: 0.50,
}
LOW = {BESLabel.MILD_NEGATIVE_DRIFT.value, BESLabel.SIGNIFICANT_NEGATIVE_DRIFT.value, BESLabel.DETERIORATING.value}
_VERY_LOW = {BESLabel.SIGNIFICANT_NEGATIVE_DRIFT.value, BESLabel.DETERIORATING.value}
# In a very bad stretch, only what shows she remembers them. Not goals, not observations about them.
_KIND = {_Kind.EMOTIONAL_CHECK_IN.value, _Kind.THREAD_FOLLOW_UP.value, _Kind.SILENCE_BREAK.value}
_EARLY_DAYS = {_Kind.THREAD_FOLLOW_UP.value, _Kind.UPCOMING_DATE_REMINDER.value}      # with someone she barely knows
_ASLEEP = {"late_night", "early_morning"}
_RARELY_AROUND = 0.05
_TALKING_MINUTES = 5
_MAX_ATTEMPTS = 5
# Asked days later these are no use, so they do not wait out the longer gap after unanswered messages. Still one a day.
_CANNOT_WAIT = re.compile(r"\b(surgery|operation|hospital|diagnos\w+|biopsy|scan results?|test results?|exams?|interview|"
                          r"funeral|court|hearing|wedding)\b", re.IGNORECASE)
_FIRST_GAP_HOURS, _LONGEST_GAP_HOURS = 48.0, 21 * 24.0


def unanswered_backoff(answered: Iterable[bool]) -> float:
    """Hours to leave between messages, given whether the latest ones (newest first) were answered: doubles with each in
    a row that was not."""
    gap = _FIRST_GAP_HOURS
    for was_answered in answered:
        if was_answered:
            break
        gap *= 2
    return min(_LONGEST_GAP_HOURS, gap)


def welcome(item_type: str, timing: Timing) -> float:
    """0 to 1: how this kind of message has gone over lately. 1 until there is something to go on."""
    answered, sent = timing.answered.get(item_type, (0, 0))
    return (1 + answered) / (1 + sent)


def priority(item: ProactiveItem, timing: Timing) -> float:
    """What matters most, sooner as its time runs out, and less of what they do not answer."""
    running_out = 0.0
    if item.earliest_send_time and item.expiry_time and timing.now > item.earliest_send_time:
        running_out = min(1.0, (timing.now - item.earliest_send_time) / (item.expiry_time - item.earliest_send_time))
    care = 1.5 if timing.mood in LOW and item.item_type == _Kind.EMOTIONAL_CHECK_IN.value else 1.0
    return _WORTH[item.item_type] * (1 + 0.5 * running_out) * care * welcome(item.item_type, timing)


def expire(items: Iterable[ProactiveItem], now: datetime) -> list[ProactiveItem]:
    gone = [i for i in items if i.expiry_time and now > i.expiry_time]
    for item in gone:
        item.status = ItemStatus.EXPIRED.value
    return gone


def why_not_now(timing: Timing) -> str:
    """What stops any message at all from going out right now, or ""."""
    if not timing.enabled:
        return "turned_off"
    if timing.quiet_until and timing.now < timing.quiet_until:
        return "user_quiet_period"
    if timing.stage == "new":
        return "relationship_too_new"
    if timing.part_of_day in _ASLEEP:
        return "late_night_block"
    if timing.usual_parts and timing.usual_parts.get(timing.part_of_day, 0.0) < _RARELY_AROUND:
        return "not_when_they_are_around"
    if timing.minutes_since_last_message < _TALKING_MINUTES:
        return "active_session"
    if timing.sent_today:
        return "daily_cap_reached"
    if timing.after_crisis:
        return "post_crisis_sensitivity"
    if timing.last_sent_at and timing.now - timing.last_sent_at < timedelta(hours=timing.min_gap_hours):
        return GAP
    return ""


def cannot_wait(item: ProactiveItem) -> bool:
    return item.item_type == _Kind.THREAD_FOLLOW_UP.value and bool(_CANNOT_WAIT.search(item.content_basis))


def why_not_this(item: ProactiveItem, timing: Timing) -> str:
    """What stops this one, or ""."""
    if item.earliest_send_time and timing.now < item.earliest_send_time:
        return "before_earliest_send_time"
    if timing.mood in _VERY_LOW and item.item_type not in _KIND:
        return "not_in_a_bad_stretch"
    if timing.stage == "acquaintance" and item.item_type not in _EARLY_DAYS:
        return "too_early_for_this"
    if not item.content_basis.strip() or item.send_attempt_count >= _MAX_ATTEMPTS:
        return "nothing_good_to_say"
    return ""
