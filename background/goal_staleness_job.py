"""Layer 7: a goal nobody has mentioned for a long time quietly stops counting as active."""
from __future__ import annotations

from datetime import UTC, datetime

from backend.layer7_goals import OPEN, GoalStatus, let_rest


def run(app) -> dict:
    goals = app.goals.load_by_status([*OPEN, GoalStatus.TENTATIVE.value])
    changed = let_rest(goals, datetime.now(UTC))
    for goal in changed:
        app.goals.save(goal)
    return {"scanned": len(goals), "changed": len(changed)}
