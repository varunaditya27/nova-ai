"""Layer 10 SC-2: once a week is over (Monday to Sunday), write its entry, from what happened in it."""
from __future__ import annotations

from datetime import UTC, datetime, timedelta

from api.records import emotional_records, episodic_records, narrator, session_records
from backend.layer7_goals.schemas import GoalStatus
from backend.layer10_longitudinal.weekly_summary import generate_weekly_summary

_BASELINE = timedelta(days=60)


def run(app) -> dict:
    now = datetime.now(UTC)
    today = app.clock.today(now)
    end = today - timedelta(days=today.weekday() + 1)              # last Sunday
    start = end - timedelta(days=6)
    previous = app.longitudinal.latest(period="weekly")
    if previous is not None and previous.week_end_date >= end:
        return {"written": False, "reason": "already written"}
    since = now - _BASELINE
    sessions = [s for s in session_records(app, since) if start <= s.date <= end]
    if not sessions:
        return {"written": False, "reason": "we did not talk that week"}
    goals = app.goals.load_by_status([GoalStatus.ACTIVE.value, GoalStatus.ON_TRACK.value])
    summary = generate_weekly_summary(
        app.default_user_id, start, end, episodic_records(app, since), emotional_records(app, since), sessions,
        goals=goals, previous_week_summary=previous, baseline_records=emotional_records(app, since),
        narrate_fn=narrator(app), now=now)
    app.longitudinal.save_summary(summary, period="weekly")
    return {"written": True, "week_of": start.isoformat(), "sessions": len(sessions)}
