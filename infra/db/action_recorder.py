"""Postgres-backed Layer-8 ActionRecorder — durable, append-only tool-execution audit.

Same interface as the in-memory ``ActionRecorder``; every record lives in the ``tool_action`` table
(payload = serialized ``ActionRecord``), so history and undo survive restarts.
Bound to one user; all reads are user-scoped.
"""
from __future__ import annotations

from typing import Optional

import infra.db.models as m
from backend.layer8_tools.action_recorder import ActionRecorder
from backend.layer8_tools.schemas import ActionRecord
from infra.db.engine import session_scope
from infra.db.memory_serde import from_jsonable, to_jsonable


class PostgresActionRecorder(ActionRecorder):
    def __init__(self, session_factory, user_id) -> None:
        super().__init__()
        self._sf = session_factory
        self._user_id = str(user_id)

    def _save(self, action: ActionRecord) -> None:
        action.user_id = action.user_id or self._user_id
        payload = to_jsonable(action)
        with session_scope(self._sf) as s:
            row = s.query(m.ToolAction).filter_by(action_id=action.action_id).one_or_none()
            if row is None:
                s.add(m.ToolAction(
                    user_id=action.user_id, action_id=action.action_id,
                    tool_name=action.tool_name, action_type=action.action_type,
                    outcome=action.outcome, payload=payload))
            else:
                row.outcome = action.outcome
                row.payload = payload

    # ── writes funnel through record_action (record_from_result calls it) ──────
    def record_action(self, action: ActionRecord) -> str:
        self._save(action)
        return action.action_id

    def mark_undone(self, action_id) -> None:
        with session_scope(self._sf) as s:
            row = s.query(m.ToolAction).filter_by(action_id=action_id, user_id=self._user_id).one_or_none()
            if row is not None:
                row.payload = {**row.payload, "undone": True}

    def get_action_history(self, user_id: Optional[str] = None,
                           tool_name: Optional[str] = None) -> list[ActionRecord]:
        uid = str(user_id) if user_id is not None else self._user_id
        with session_scope(self._sf) as s:
            q = s.query(m.ToolAction).filter_by(user_id=uid)
            if tool_name is not None:
                q = q.filter_by(tool_name=tool_name)
            rows = q.order_by(m.ToolAction.id.desc()).all()
            return [from_jsonable(ActionRecord, dict(r.payload)) for r in rows]
