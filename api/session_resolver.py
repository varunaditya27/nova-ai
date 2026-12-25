"""Server-owned session boundaries for the single permanent thread.

A session is a stretch of conversation, so it ends after ``gap_minutes`` of silence, whichever tab
sent it. (The client's id changed on every page load and never on a tab left open for weeks, and
sessions drive relationship stage and cold-start graduation.)"""
from __future__ import annotations

import uuid
from datetime import UTC, datetime, timedelta

from api.clock import as_utc

DEFAULT_GAP_MINUTES = 30


def resolve_session_id(app, requested: str | None, now: datetime | None = None) -> str:
    now = now or datetime.now(UTC)
    last = app.messages.last_message_meta()
    if last is None:
        return requested or str(uuid.uuid4())
    last_at, last_key = last
    gap = timedelta(minutes=app.setting("system", "session_gap_minutes", DEFAULT_GAP_MINUTES))
    return last_key if last_key and now - as_utc(last_at) <= gap else str(uuid.uuid4())
