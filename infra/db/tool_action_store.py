"""What Nova did for them, kept in Postgres so it can be undone after a restart."""
from __future__ import annotations

from typing import Optional

import infra.db.models as m
from backend.layer8_tools import Action
from infra.db.engine import session_scope
from infra.db.memory_serde import from_jsonable, to_jsonable


class PostgresToolActions:
    def __init__(self, session_factory, user_id) -> None:
        self._sf = session_factory
        self._uid = str(user_id)

    def _query(self, s):
        return s.query(m.ToolAction).filter_by(user_id=self._uid)

    def save(self, action: Action) -> None:
        with session_scope(self._sf) as s:
            row = self._query(s).filter_by(action_id=action.action_id).one_or_none()
            if row is None:
                row = m.ToolAction(user_id=self._uid, action_id=action.action_id)
                s.add(row)
            row.payload = to_jsonable(action)

    def get(self, action_id: str) -> Optional[Action]:
        with session_scope(self._sf) as s:
            row = self._query(s).filter_by(action_id=action_id).one_or_none()
            return from_jsonable(Action, row.payload) if row and row.payload.get("undo_token") else None

    def latest(self, limit: int = 100) -> list[Action]:
        with session_scope(self._sf) as s:
            rows = self._query(s).order_by(m.ToolAction.id.desc()).limit(limit).all()
            return [from_jsonable(Action, r.payload) for r in rows if r.payload.get("undo_token")]

    def forget(self, message_ids: set[str], record_ids: set[str]) -> int:
        """Whatever was done because of these messages, or to these records."""
        with session_scope(self._sf) as s:
            gone = [r for r in self._query(s) if r.payload.get("source_message_id") in message_ids
                    or record_ids & set((r.payload.get("undo_token") or "").partition(":")[2].split(","))]
            for row in gone:
                s.delete(row)
            return len(gone)
