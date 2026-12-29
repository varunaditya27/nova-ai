"""Layer 10: once a week is over (Monday to Sunday), write its entry, from what happened in it."""

from __future__ import annotations

from datetime import UTC, datetime, timedelta

from api.records import emotional_records, episodic_records, goals_moved, narrator, talked_on
from backend.layer10_longitudinal import write_week


def run(app) -> dict:
    now = datetime.now(UTC)
    today = app.clock.today(now)
    end = today - timedelta(days=today.weekday() + 1)  # last Sunday
    start = end - timedelta(days=6)
    before = app.longitudinal.latest(period="weekly")
    if before is not None and before.week_end_date >= end:
        return {"written": False, "reason": "already written"}
    days = talked_on(app, start, end)
    if not days:
        return {"written": False, "reason": "we did not talk that week"}
    app.longitudinal.save_summary(
        write_week(
            app.default_user_id,
            start,
            end,
            episodes=episodic_records(app),
            moods=emotional_records(app, now - timedelta(days=21)),
            talked_on=days,
            goals_moved=goals_moved(app, start, end),
            before=before if before is not None and before.week_end_date == start - timedelta(days=1) else None,
            narrate_fn=narrator(app),
        )
    )
    return {"written": True, "week_of": start.isoformat(), "sessions": len(days)}
