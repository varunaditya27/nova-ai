"""Layer-6 candidate generation for the live turn — the goal → proactive check-in handoff.

Pure (no I/O): turns a persisted Layer-7 ``Goal`` into a Layer-6 ``ProactiveItem`` when the goal has
an upcoming deadline or milestone. The item_id names the goal and the date, so re-running this every
turn queues each date once, and the next milestone still gets its own.

Timezone-safe: goal dates may be naive or aware; everything is normalized to aware UTC before
comparison so the item's send/expiry windows stay consistent with the scheduler's aware ``now``.
"""
from __future__ import annotations

from datetime import UTC, datetime
from typing import Optional

from backend.layer6_proactivity.intake import on_goal_milestone_approaching
from backend.layer6_proactivity.schemas import ProactiveItem


def _as_utc(dt: Optional[datetime]) -> Optional[datetime]:
    if dt is None:
        return None
    return dt.replace(tzinfo=UTC) if dt.tzinfo is None else dt.astimezone(UTC)


def _nearest_future_target(goal, now: datetime):
    """The soonest upcoming (date, description) from the goal's unmet milestones or its deadline."""
    cands: list[tuple[datetime, str]] = []
    for ms in goal.milestones:
        td = _as_utc(ms.target_date)
        if td is not None and ms.status != "reached":
            cands.append((td, ms.description or ms.title or "milestone"))
    dl = _as_utc(goal.deadline)
    if dl is not None:
        cands.append((dl, goal.deadline_description or "target deadline"))
    upcoming = sorted((c for c in cands if c[0] >= now), key=lambda c: c[0])
    return upcoming[0] if upcoming else None


def goal_checkin_item(goal, now: datetime) -> Optional[ProactiveItem]:
    """A deterministic GOAL_CHECK_IN for a goal with an upcoming deadline/milestone, else None."""
    now = _as_utc(now) or datetime.now(UTC)
    target = _nearest_future_target(goal, now)
    if target is None:
        return None
    due, desc = target
    item = on_goal_milestone_approaching(
        goal_id=str(goal.goal_id),
        goal_title=goal.title,
        milestone_description=desc, due_date=due, now=now)
    item.item_id = f"goalcheck-{goal.goal_id}-{due:%Y%m%d}"      # one check-in per date, however often this runs
    return item
