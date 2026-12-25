"""Runs the jobs that are due, once a minute, for as long as the app is up.

Two threads: one only says reminders, so a chapter being written never makes one late; the other
works through everything else in order, and holds the jobs that need the model until the user has
been quiet for a few minutes, because on one machine they would be fighting over it."""
from __future__ import annotations

import logging
import threading
from datetime import UTC, datetime, timedelta

from api.clock import as_utc
from background.jobs import JOBS, is_due, run_job

logger = logging.getLogger("nova.jobs")

_TICK_S = 60.0
_IDLE = timedelta(minutes=5)
_PUNCTUAL = ("reminders",)


def run_due(app, names) -> list[str]:
    """Run whichever of ``names`` are due. One failing never stops the next."""
    ran = []
    for name in names:
        try:
            if not is_due(app, name) or (JOBS[name].thinks and not _quiet(app)):
                continue
            logger.info("job %s -> %s", name, run_job(app, name))
            ran.append(name)
        except Exception:
            logger.exception("job %s failed", name)
            app.jobs.record(name, datetime.now(UTC), {"error": True})
    return ran


def _quiet(app) -> bool:
    last = as_utc(app.messages.last_from("user"))
    return last is None or datetime.now(UTC) - last >= _IDLE


class Scheduler:
    def __init__(self, app) -> None:
        self._stop = threading.Event()
        everything_else = [n for n in JOBS if n not in _PUNCTUAL]
        self._threads = [threading.Thread(target=self._loop, args=(app, names), daemon=True, name=f"jobs-{i}")
                         for i, names in enumerate((_PUNCTUAL, everything_else))]
        for thread in self._threads:
            thread.start()

    def _loop(self, app, names) -> None:
        while not self._stop.wait(_TICK_S):
            run_due(app, names)

    def shutdown(self) -> None:
        self._stop.set()
        for thread in self._threads:
            thread.join(timeout=5)


def start_scheduler(app):
    """None when ``scheduler.enabled`` is off (tests, scripts)."""
    return Scheduler(app) if app.setting("scheduler", "enabled", False) else None
