"""Reminders and notes, kept in Postgres."""
from __future__ import annotations

from datetime import UTC, datetime
from typing import Optional

import infra.db.models as m
from backend.layer8_tools import ToolRecord
from infra.db.engine import session_scope

_FIELDS = ("kind", "status", "text", "due_at", "fired_at", "source_message_ids")


def _utc(moment: Optional[datetime]) -> Optional[datetime]:
    if moment is None:
        return None
    return moment.astimezone(UTC) if moment.tzinfo else moment.replace(tzinfo=UTC)


def _record(row) -> ToolRecord:
    return ToolRecord(record_id=row.record_id, kind=row.kind, status=row.status, text=row.text,
                      due_at=_utc(row.due_at), fired_at=_utc(row.fired_at), created_at=_utc(row.created_at),
                      source_message_ids=list(row.source_message_ids or []))


class PostgresToolRecords:
    def __init__(self, session_factory, user_id) -> None:
        self._sf = session_factory
        self._uid = str(user_id)

    def save(self, record: ToolRecord) -> None:
        with session_scope(self._sf) as s:
            row = s.query(m.ToolRecordRow).filter_by(user_id=self._uid, record_id=record.record_id).one_or_none()
            if row is None:
                row = m.ToolRecordRow(user_id=self._uid, record_id=record.record_id)
                s.add(row)
            for name in _FIELDS:
                value = getattr(record, name)
                setattr(row, name, _utc(value) if name.endswith("_at") else value)

    def get(self, record_id: str) -> Optional[ToolRecord]:
        with session_scope(self._sf) as s:
            row = s.query(m.ToolRecordRow).filter_by(user_id=self._uid, record_id=record_id).one_or_none()
            return _record(row) if row else None

    def open(self, kind: str) -> list[ToolRecord]:
        with session_scope(self._sf) as s:
            rows = (s.query(m.ToolRecordRow).filter_by(user_id=self._uid, kind=kind, status="open")
                    .order_by(m.ToolRecordRow.due_at, m.ToolRecordRow.id).all())
            return [_record(r) for r in rows]

    def forget(self, message_ids: set[str]) -> set[str]:
        """What they asked her to keep in these messages, whatever became of it."""
        with session_scope(self._sf) as s:
            gone = [r for r in s.query(m.ToolRecordRow).filter_by(user_id=self._uid)
                    if message_ids & set(r.source_message_ids or [])]
            ids = {r.record_id for r in gone}
            for row in gone:
                s.delete(row)
            return ids

    def due(self, now: datetime) -> list[ToolRecord]:
        """Reminders whose time has come and that Nova has not said yet."""
        with session_scope(self._sf) as s:
            rows = (s.query(m.ToolRecordRow)
                    .filter_by(user_id=self._uid, kind="reminder", status="open", fired_at=None)
                    .filter(m.ToolRecordRow.due_at <= now).order_by(m.ToolRecordRow.due_at).all())
            return [_record(r) for r in rows]
