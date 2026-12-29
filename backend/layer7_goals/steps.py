"""Breaking a new goal into steps they could say they have done, and a habit or two that carry it."""

from __future__ import annotations

import json
from collections.abc import Callable
from datetime import datetime
from typing import Optional

from backend.layer7_goals.schemas import Goal, Habit, Milestone, NoteKind

_SYSTEM = "You break a goal into steps, in the person's own terms. Return JSON only."


def _prompt(goal: Goal, today: datetime) -> str:
    deadline = goal.deadline.date().isoformat() if goal.deadline else goal.deadline_description or "none"
    way = "; ".join(goal.noted(NoteKind.IN_THE_WAY)) or "not said"
    return (
        f"Today is {today:%A} {today.date()}.\nGoal: {goal.title}\nWhat they said: {goal.raw_statement}\n"
        f"Deadline: {deadline}\nHow they measure it: {goal.metric_description or 'not said'}\nWhat makes it hard: {way}\n\n"
        '{"milestones": [{"title": "short", "description": "one sentence", "target_date": "YYYY-MM-DD or null"}], '
        '"habits": [{"title": "short, starts with a verb", "frequency": "daily" or "weekly", '
        '"target_count_per_period": 3}]}\n'
        "Two to four milestones, each something they could say they have done. One or two habits. "
        "Dates fall between today and "
        "the deadline; with no deadline, use null."
    )


def _date(value, zone) -> Optional[datetime]:
    try:
        return datetime.fromisoformat(str(value)[:10]).replace(tzinfo=zone)
    except ValueError:
        return None


def _count(value) -> int:
    try:
        return max(1, int(value))
    except (TypeError, ValueError):
        return 1


def plan(goal: Goal, now: datetime, read_fn: Callable[[str, list, str], str]) -> tuple[list[Milestone], list[Habit]]:
    data = json.loads(read_fn(_SYSTEM, [], _prompt(goal, now)))
    if not isinstance(data, dict):
        return [], []
    steps = [m for m in data.get("milestones") or [] if isinstance(m, dict) and m.get("title")]
    return (
        [
            Milestone(
                title=str(m["title"]),
                description=str(m.get("description") or ""),
                progress_weight=1.0 / len(steps),
                target_date=_date(m.get("target_date"), now.tzinfo),
            )
            for m in steps
        ],
        [
            Habit(
                title=str(h["title"]),
                frequency="daily" if h.get("frequency") == "daily" else "weekly",
                target_count_per_period=_count(h.get("target_count_per_period")),
            )
            for h in data.get("habits") or []
            if isinstance(h, dict) and h.get("title")
        ],
    )
