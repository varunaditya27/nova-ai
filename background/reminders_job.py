"""Say the reminders whose time has come."""
from __future__ import annotations

from datetime import UTC, datetime, timedelta

from api.outreach import say_first
from api.steps.tools import when_words

_LATE = timedelta(minutes=20)


def run(app) -> dict:
    now = datetime.now(UTC)
    due = app.records.due(now)
    for reminder in due:
        late = now - reminder.due_at > _LATE            # the computer was off when it came due
        was = f" (you wanted this {when_words(app, reminder.due_at, now)}; I wasn't running then)" if late else ""
        say_first(app, f"You asked me to remind you: {reminder.text}{was}.", f"reminder-{reminder.record_id}", now)
        reminder.fired_at, reminder.status = now, "done"
        app.records.save(reminder)
    return {"said": len(due)}
