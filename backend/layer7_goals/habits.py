"""SC-5 — Habits: counted from what they mention doing, never from a form (architecture doc §7)."""

from __future__ import annotations

import re
from collections.abc import Callable
from datetime import datetime
from typing import Optional

from backend.layer7_goals import progress_monitor
from backend.layer7_goals.schemas import (
    Goal,
    GoalSignalEvent,
    GoalSignalEventType,
    Habit,
    HabitFrequency,
    ProgressSignalType,
)

# First-person past-tense statements of having *done* the thing ("I went for a run this morning")
# — a habit check-in that the generic progress keywords ("did it", "stuck to it") would miss.
_DID_THE_THING = re.compile(
    r"\b(i|we)\s+(just |finally |also |actually )?(went|did|ran|walked|worked out|practi[sc]ed|"
    r"studied|read|wrote|meditated|stretched|cooked|trained|completed|finished|stuck|kept)\b",
    re.IGNORECASE)
_MIN_HABIT_SEMANTIC = 0.5


def _period(when: datetime, frequency: str) -> int:
    """Day index, or Monday-aligned week index for weekly habits — consecutive periods differ by 1."""
    day = when.date().toordinal()
    return (day - 1) // 7 if frequency == HabitFrequency.WEEKLY.value else day


def record_habit_check_in(
    goal: Goal, message: str, similarity_fn: Callable[[str, str], float], now: datetime,
    message_id: str = "",
) -> Optional[Habit]:
    """Count the message as a check-in on the goal's best-matching active habit (§7 SC-5).

    ``now`` is local time: a day is their day. Idempotent per period (two runs in one day are one
    daily check-in); a missed period resets the streak to 1. Returns the updated habit, or None when nothing was checked in.
    """
    positive = progress_monitor.classify_progress_signal(message, goal)
    done = _DID_THE_THING.search(message or "") or (
        positive is not None and positive.signal_type in (
            ProgressSignalType.PROGRESS_POSITIVE.value, ProgressSignalType.COMPLETED.value))
    if not done:
        return None
    scored = [(similarity_fn(message, f"{h.title} {h.description}".strip()), h)
              for h in goal.habits if h.status == "active"]
    if not scored:
        return None
    best_score, habit = max(scored, key=lambda t: t[0])
    if best_score < _MIN_HABIT_SEMANTIC:
        return None
    period = _period(now, habit.frequency)
    last = None if habit.last_checked_in is None else _period(habit.last_checked_in, habit.frequency)
    if last == period:
        return None
    habit.current_streak = habit.current_streak + 1 if last == period - 1 else 1
    habit.best_streak = max(habit.best_streak, habit.current_streak)
    habit.total_check_ins += 1
    habit.last_checked_in = now
    goal.progress_score = min(1.0, goal.progress_score + progress_monitor.PROGRESS_DELTAS["habit_checked"])
    goal.signal_events.append(GoalSignalEvent(
        goal_id=goal.goal_id, event_type=GoalSignalEventType.HABIT_CHECKED.value,
        timestamp=now, source_message_id=message_id, confidence=best_score))
    goal.momentum_score = progress_monitor.compute_momentum(goal.signal_events, now=now)
    goal.last_mentioned_at = now
    return habit
