"""SC-5 — Goal Decomposer (architecture doc §7).

Breaks a newly active goal into milestones (discrete checkpoints) and habits (recurring
supporting behaviors), and registers near-term milestones with Layer 6's proactive queue.
Runs asynchronously off the message path (triggered on transition to ``active``).

The decomposition LLM is injected as ``llm_fn`` and the milestone-completion comparison as
``similarity_fn``, so the component runs offline. The Layer 6 handoff reuses Layer 6's
intake contract (`on_goal_milestone_approaching`), closing the loop the Proactive Engine
already consumes.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from datetime import datetime, timezone
from typing import Optional

from backend.layer6_proactivity.intake import on_goal_milestone_approaching
from backend.layer7_goals.schemas import (
    Goal,
    Habit,
    HabitFrequency,
    Milestone,
    MilestoneStatus,
    ProgressSignalClassification,
    ProgressSignalType,
)

_HANDOFF_HORIZON_DAYS = 90
_MILESTONE_MATCH_THRESHOLD = 0.70
_FREQUENCIES = {f.value for f in HabitFrequency}


def _parse_date(value) -> Optional[datetime]:
    if not value:
        return None
    if isinstance(value, datetime):
        return value
    try:
        return datetime.fromisoformat(str(value))
    except (ValueError, TypeError):
        return None


def _count(value) -> int:
    try:
        return max(1, int(value))
    except (TypeError, ValueError):
        return 1


def build_decomposition_prompt(goal: Goal, today: datetime) -> str:
    """Assemble the decomposition prompt (architecture doc §7.3)."""
    deadline = goal.deadline.date().isoformat() if goal.deadline else (goal.deadline_description or "none")
    return (
        f"Today is {today:%A} {today.date().isoformat()}. Someone told a friend about this goal. Suggest how "
        f"it breaks down, in their own terms.\n\nGoal: {goal.title}\nWhat they said: {goal.raw_statement}\n"
        f"Deadline: {deadline}\nHow they measure it: {goal.metric_description or 'not said'}\n\n"
        "Return JSON with exactly these keys:\n"
        '{"milestones": [{"title": "short", "description": "one sentence", "target_date": "YYYY-MM-DD or null"}], '
        '"habits": [{"title": "short, starts with a verb", "frequency": "daily" or "weekly", '
        '"target_count_per_period": 3}]}\n'
        "Two to four milestones, each something they could say they have done. One or two habits. Dates must "
        "fall between today and the deadline; with no deadline, use null.")


def decompose_goal(
    goal: Goal,
    llm_fn: Optional[Callable[[str], object]] = None,
    now: Optional[datetime] = None,
) -> tuple[list[Milestone], list[Habit]]:
    """Decompose a goal into milestones + habits (architecture doc §7.3).

    Returns ``([], [])`` when no ``llm_fn`` is supplied or the call fails (§10 — milestones
    are left empty and decomposition is retried after the next session).
    """
    now = now or datetime.now(timezone.utc)
    if llm_fn is None:
        return [], []
    try:
        raw = llm_fn(build_decomposition_prompt(goal, now))
    except Exception:
        return [], []
    if isinstance(raw, str):
        try:
            raw = json.loads(raw)
        except (ValueError, TypeError):
            return [], []
    if not isinstance(raw, dict):
        return [], []

    steps = [m for m in raw.get("milestones") or [] if isinstance(m, dict) and m.get("title")]
    milestones = [
        Milestone(
            goal_id=goal.goal_id,
            title=m.get("title", ""),
            description=m.get("description", ""),
            target_date=_parse_date(m.get("target_date")),
            progress_weight=1.0 / len(steps),
            created_at=now,
            created_by="system",
        )
        for m in steps
    ]
    habits = [
        Habit(
            goal_id=goal.goal_id,
            title=h.get("title", ""),
            description=h.get("description", ""),
            frequency=(h.get("frequency") if h.get("frequency") in _FREQUENCIES
                       else HabitFrequency.WEEKLY.value),
            target_count_per_period=_count(h.get("target_count_per_period")),
            created_at=now,
        )
        for h in raw.get("habits") or [] if isinstance(h, dict) and h.get("title")
    ]
    return milestones, habits


def register_milestones_with_layer6(goal: Goal, now: Optional[datetime] = None) -> list:
    """Register near-term dated milestones with Layer 6's queue (architecture doc §7.4)."""
    now = now or datetime.now(timezone.utc)
    items = []
    for milestone in goal.milestones:
        if not milestone.target_date:
            continue
        days_until = (milestone.target_date - now).days
        if 0 < days_until <= _HANDOFF_HORIZON_DAYS:
            items.append(on_goal_milestone_approaching(
                goal_id=goal.goal_id,
                goal_title=goal.title,
                milestone_description=milestone.description or milestone.title,
                due_date=milestone.target_date,
                now=now,
            ))
    return items


def check_milestone_completion(
    goal: Goal,
    user_message: str,
    progress_signal: ProgressSignalClassification,
    similarity_fn: Optional[Callable[[str, str], float]] = None,
) -> Optional[Milestone]:
    """Detect whether a pending milestone was just reached (architecture doc §7.5)."""
    if progress_signal.signal_type not in (
        ProgressSignalType.PROGRESS_POSITIVE.value, ProgressSignalType.COMPLETED.value
    ):
        return None
    sim = similarity_fn or (lambda a, b: 0.0)
    for milestone in goal.milestones:
        if milestone.status != MilestoneStatus.PENDING.value:
            continue
        text = f"{milestone.title} {milestone.description}".strip()
        if sim(text, user_message) > _MILESTONE_MATCH_THRESHOLD:
            return milestone
    return None
