"""Their goals, one row each."""
from __future__ import annotations

from collections.abc import Iterable
from typing import Optional

import infra.db.models as m
from backend.layer7_goals import Goal
from infra.db.engine import session_scope
from infra.db.memory_serde import from_jsonable, to_jsonable


class PostgresGoalStore:
    def __init__(self, session_factory, user_id) -> None:
        self._sf = session_factory
        self._user_id = str(user_id)

    def _row(self, s, goal_id: str):
        return s.query(m.Goal).filter_by(goal_id=str(goal_id), user_id=self._user_id).one_or_none()

    def save(self, goal: Goal) -> None:
        with session_scope(self._sf) as s:
            row = self._row(s, goal.goal_id)
            if row is None:
                s.add(m.Goal(user_id=self._user_id, goal_id=goal.goal_id, status=goal.status, payload=to_jsonable(goal)))
            else:
                row.status, row.payload = goal.status, to_jsonable(goal)

    def get(self, goal_id: str) -> Optional[Goal]:
        with session_scope(self._sf) as s:
            row = self._row(s, goal_id)
            return from_jsonable(Goal, row.payload) if row else None

    def delete(self, goal_id: str) -> bool:
        with session_scope(self._sf) as s:
            row = self._row(s, goal_id)
            if row is not None:
                s.delete(row)
            return row is not None

    def load_by_status(self, statuses: Iterable[str]) -> list[Goal]:
        with session_scope(self._sf) as s:
            rows = s.query(m.Goal).filter(m.Goal.user_id == self._user_id, m.Goal.status.in_(list(statuses))).all()
            return [from_jsonable(Goal, r.payload) for r in rows]
