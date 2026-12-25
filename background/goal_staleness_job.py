"""Layer 7 SC-2 (§5.6): a goal nobody has mentioned for a long time quietly stops counting as active."""
from __future__ import annotations

from datetime import UTC, datetime

from backend.layer7_goals.progress_monitor import run_staleness_scan

_OPEN = ["tentative", "active", "on_track", "at_risk"]


def run(app) -> dict:
    now = datetime.now(UTC)
    goals = {g.goal_id: g for g in app.goals.load_by_status(_OPEN)}
    changes = run_staleness_scan(list(goals.values()), now=now)
    for change in changes:
        goal = goals[change.goal_id]
        goal.status, goal.status_changed_at = change.new_status, now
        app.goals.update_goal(goal)
    return {"scanned": len(goals), "changed": len(changes)}
