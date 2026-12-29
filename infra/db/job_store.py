"""When each background job last ran, and its result."""
from __future__ import annotations

from datetime import UTC, datetime
from typing import Optional

import infra.db.models as m
from infra.db.engine import session_scope


class PostgresJobStore:
    def __init__(self, session_factory, user_id) -> None:
        self._sf = session_factory
        self._uid = str(user_id)

    def record(self, name: str, ran_at: datetime, result: dict) -> None:
        with session_scope(self._sf) as s:
            row = s.query(m.JobRun).filter_by(user_id=self._uid, name=name).one_or_none()
            if row is None:
                s.add(m.JobRun(user_id=self._uid, name=name, ran_at=ran_at, payload=result))
            else:
                row.ran_at, row.payload = ran_at, result

    def last(self, name: str) -> Optional[tuple[datetime, dict]]:
        with session_scope(self._sf) as s:
            row = s.query(m.JobRun).filter_by(user_id=self._uid, name=name).one_or_none()
            if row is None:
                return None
            at = row.ran_at if row.ran_at.tzinfo else row.ran_at.replace(tzinfo=UTC)
            return at, dict(row.payload or {})

    def clear(self, name: str) -> None:
        """Make a job due now."""
        with session_scope(self._sf) as s:
            s.query(m.JobRun).filter_by(user_id=self._uid, name=name).delete()
