"""The background jobs: what each does, how often it is due, and whether it needs the model.

A job is a plain ``run(app) -> dict``. ``run_job`` records when it ran and what it found, so a weekly
job that was due while the computer was off runs at the next start, not a week later."""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Optional

from api import outreach, sittings
from background import (
    consolidation_job,
    dependency_monitor_job,
    distress_gap_job,
    goal_staleness_job,
    index_job,
    integrity_check_job,
    life_calendar_job,
    narrative_arc_job,
    pattern_detection_job,
    reminders_job,
    social_pattern_job,
    unread_job,
    weekly_summary_job,
)


@dataclass(frozen=True)
class Job:
    run: Callable
    every: timedelta
    thinks: bool = False          # uses the model, so it waits until nobody is talking to Nova


_RETRY = timedelta(hours=1)      # after a failure; a weekly job must not lose its week
_MINUTE, _HOUR, _DAY = timedelta(minutes=1), timedelta(hours=1), timedelta(days=1)

JOBS: dict[str, Job] = {
    "reminders": Job(reminders_job.run, _MINUTE),
    "proactive_check": Job(outreach.check, 15 * _MINUTE, thinks=True),
    "unread_messages": Job(unread_job.run, 10 * _MINUTE, thinks=True),
    "sitting_notes": Job(sittings.run, 10 * _MINUTE, thinks=True),
    "memory_consolidation": Job(consolidation_job.run, 6 * _HOUR, thinks=True),
    "index_rebuild": Job(index_job.run, _DAY),
    "integrity_check": Job(integrity_check_job.run, _DAY),
    "distress_gap": Job(distress_gap_job.run, _DAY),
    "life_calendar": Job(life_calendar_job.run, _DAY, thinks=True),
    "longitudinal_summary": Job(weekly_summary_job.run, _DAY, thinks=True),   # writes last week once
    "goal_staleness": Job(goal_staleness_job.run, 7 * _DAY),
    "pattern_detection": Job(pattern_detection_job.run, 7 * _DAY),
    "social_pattern_detection": Job(social_pattern_job.run, 7 * _DAY),
    "dependency_monitor": Job(dependency_monitor_job.run, 7 * _DAY),
    "narrative_arc": Job(narrative_arc_job.run, 7 * _DAY, thinks=True),
}


def run_job(app, name: str) -> dict:
    result = JOBS[name].run(app)
    app.jobs.record(name, datetime.now(UTC), result)
    return result


def is_due(app, name: str, now: Optional[datetime] = None) -> bool:
    last = app.jobs.last(name)
    if last is None:
        return True
    ran_at, result = last
    wait = min(JOBS[name].every, _RETRY) if result.get("error") else JOBS[name].every
    return (now or datetime.now(UTC)) - ran_at >= wait
