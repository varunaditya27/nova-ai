"""Open threads: something they said was coming up, waiting to be asked about. For one user."""
from __future__ import annotations

from typing import Optional

import infra.db.models as m
from backend.layer1_input import NarrativeThread, ThreadStatus
from infra.db.engine import session_scope
from infra.db.memory_serde import from_jsonable, to_jsonable


class PostgresThreadStore:
    def __init__(self, session_factory, user_id) -> None:
        self._sf = session_factory
        self._user_id = str(user_id)

    def save(self, thread: NarrativeThread) -> None:
        with session_scope(self._sf) as s:
            row = s.query(m.NarrativeThreadRow).filter_by(
                thread_id=str(thread.thread_id), user_id=self._user_id).one_or_none()
            payload = to_jsonable(thread)
            if row is None:
                s.add(m.NarrativeThreadRow(
                    user_id=self._user_id, thread_id=str(thread.thread_id),
                    status=thread.status, follow_up_due_at=thread.follow_up_due_at,
                    payload=payload))
            else:
                row.status = thread.status
                row.follow_up_due_at = thread.follow_up_due_at
                row.payload = payload

    def get_all(self, status: Optional[ThreadStatus] = None) -> list[NarrativeThread]:
        with session_scope(self._sf) as s:
            q = s.query(m.NarrativeThreadRow).filter_by(user_id=self._user_id)
            if status is not None:
                q = q.filter_by(status=status.value if hasattr(status, "value") else status)
            return [from_jsonable(NarrativeThread, dict(r.payload)) for r in q.all()]

    def mark_status(self, thread_id, status: ThreadStatus) -> None:
        with session_scope(self._sf) as s:
            row = s.query(m.NarrativeThreadRow).filter_by(
                thread_id=str(thread_id), user_id=self._user_id).one_or_none()
            if row is None:
                return
            row.status = status.value
            payload = dict(row.payload)
            payload["status"] = status.value
            row.payload = payload

    def get(self, thread_id) -> Optional[NarrativeThread]:
        with session_scope(self._sf) as s:
            row = s.query(m.NarrativeThreadRow).filter_by(
                thread_id=str(thread_id), user_id=self._user_id).one_or_none()
            return from_jsonable(NarrativeThread, dict(row.payload)) if row else None

    def snooze(self, thread_id, until) -> None:
        """It has been asked about. The first time it rests; the second time it is let go."""
        thread = self.get(thread_id)
        if thread is None:
            return
        thread.times_asked += 1
        thread.snooze_until = until
        if thread.times_asked >= 2:
            thread.status = ThreadStatus.EXPIRED
        self.save(thread)

    def delete(self, thread_id) -> None:
        with session_scope(self._sf) as s:
            s.query(m.NarrativeThreadRow).filter_by(thread_id=str(thread_id), user_id=self._user_id).delete()
