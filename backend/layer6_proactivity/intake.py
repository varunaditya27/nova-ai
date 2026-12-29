"""Reasons to write first. Each turns something another layer knows into one item, with the days it makes sense on."""

from __future__ import annotations

from datetime import datetime, timedelta
from typing import Optional

from backend.layer1_input import NarrativeThread
from backend.layer6_proactivity.schemas import ProactiveItem, ProactiveItemType

_Kind = ProactiveItemType
_HARD = -0.6  # how they sounded when they left
_QUIET_DAYS = 3
_LONG_SILENCE = 10  # days, or three times their usual gap if that is longer


def _item(kind: _Kind, item_id: str, basis: str, now: datetime, *, starts: datetime, days: int, **more) -> ProactiveItem:
    return ProactiveItem(
        item_id=item_id,
        item_type=kind.value,
        content_basis=basis,
        created_at=now,
        earliest_send_time=starts,
        expiry_time=starts + timedelta(days=days),
        **more,
    )


def on_thread_due(thread: NarrativeThread, now: datetime) -> ProactiveItem:
    return _item(
        _Kind.THREAD_FOLLOW_UP,
        f"thread-{thread.thread_id}",
        thread.summary,
        now,
        starts=thread.follow_up_due_at,
        days=7,
        felt=thread.felt,
    )


def on_quiet_after_a_hard_talk(about: str, left_at: datetime, valence: float, now: datetime) -> Optional[ProactiveItem]:
    if valence >= _HARD or (now - left_at).days < _QUIET_DAYS:
        return None
    return _item(
        _Kind.EMOTIONAL_CHECK_IN, f"distressgap-{left_at:%Y%m%d%H%M}", about, now, starts=now + timedelta(hours=6), days=14
    )


def on_long_silence(about: str, left_at: datetime, usual_gap_days: float, now: datetime) -> Optional[ProactiveItem]:
    """Once per silence. ``about``: what they last talked about."""
    if (now - left_at).days < max(_LONG_SILENCE, 3 * usual_gap_days):
        return None
    return _item(_Kind.SILENCE_BREAK, f"silence-{left_at:%Y%m%d%H%M}", about, now, starts=now, days=30)


def on_goal_date(goal_id: str, title: str, coming_up: str, due: datetime, now: datetime) -> ProactiveItem:
    """One check-in per date, however often this runs."""
    return _item(
        _Kind.GOAL_CHECK_IN,
        f"goalcheck-{goal_id}-{due:%Y%m%d}",
        f"{title}. Coming up: {coming_up}",
        now,
        starts=due - timedelta(days=1),
        days=5,
        source_goal_id=goal_id,
    )


def on_pattern(pattern_id: str, description: str, now: datetime) -> ProactiveItem:
    return _item(
        _Kind.BEHAVIORAL_PATTERN_SURFACING,
        f"pattern-{pattern_id}",
        description,
        now,
        starts=now + timedelta(days=1),
        days=20,
    )


def on_look_back(packet_id: str, headline: str, narrative: str, now: datetime) -> ProactiveItem:
    return _item(
        _Kind.RETROSPECTIVE_REFLECTION,
        f"retro-{packet_id}",
        f"{headline.rstrip('.')}. {narrative}",
        now,
        starts=now,
        days=14,
    )


def on_a_day_come_round(entry_id: str, title: str, now: datetime) -> ProactiveItem:
    return _item(_Kind.UPCOMING_DATE_REMINDER, f"calendar-{entry_id}", title, now, starts=now, days=3)
