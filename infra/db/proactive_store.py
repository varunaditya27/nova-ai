"""Postgres-backed Layer-6 proactive queue — durable outreach candidates.

Persists Layer-6 ``ProactiveItem`` domain objects (JSONB payload keyed by ``item_id``) so the
proactive queue survives restarts and the scheduler's proactive-check job can load, re-prioritize,
and write items back. Bound to one user; all queries are user-scoped.
"""
from __future__ import annotations

from typing import Optional

import infra.db.models as m
from backend.layer6_proactivity.schemas import ProactiveItem
from infra.db.engine import session_scope
from infra.db.memory_serde import from_jsonable, to_jsonable


class PostgresProactiveQueue:
    def __init__(self, session_factory, user_id) -> None:
        self._sf = session_factory
        self._user_id = str(user_id)

    def upsert(self, item: ProactiveItem) -> str:
        with session_scope(self._sf) as s:
            row = s.query(m.ProactiveItem).filter_by(
                item_id=item.item_id, user_id=self._user_id).one_or_none()
            payload = to_jsonable(item)
            if row is None:
                s.add(m.ProactiveItem(
                    user_id=self._user_id, item_id=item.item_id, item_type=item.item_type,
                    status=item.status, payload=payload))
            else:
                row.item_type = item.item_type
                row.status = item.status
                row.payload = payload
        return item.item_id

    def propose(self, item: ProactiveItem) -> bool:
        """Queue a candidate only if its id is new. Every turn re-derives the same candidates, and
        re-writing one used to un-send it and wipe the message already written for it."""
        with session_scope(self._sf) as s:
            if s.query(m.ProactiveItem).filter_by(item_id=item.item_id, user_id=self._user_id).first():
                return False
            s.add(m.ProactiveItem(user_id=self._user_id, item_id=item.item_id, item_type=item.item_type,
                                  status=item.status, payload=to_jsonable(item)))
            return True

    def get(self, item_id: str) -> Optional[ProactiveItem]:
        with session_scope(self._sf) as s:
            row = s.query(m.ProactiveItem).filter_by(item_id=item_id, user_id=self._user_id).one_or_none()
            return from_jsonable(ProactiveItem, dict(row.payload)) if row else None

    def withdraw(self, item_id: str) -> None:
        """It came up in conversation (or stopped mattering): never bring it up again unprompted."""
        item = self.get(item_id)
        if item is not None and item.status == "pending":
            item.status = "expired"
            self.upsert(item)

    def delete(self, item_id: str) -> None:
        with session_scope(self._sf) as s:
            s.query(m.ProactiveItem).filter_by(item_id=item_id, user_id=self._user_id).delete()

    def for_goal(self, goal_id: str) -> list[ProactiveItem]:
        return [i for i in self.load() if i.source_goal_id == str(goal_id)]

    def save_all(self, items) -> None:
        for item in items or []:
            self.upsert(item)

    def load(self, statuses: Optional[list] = None) -> list[ProactiveItem]:
        with session_scope(self._sf) as s:
            q = s.query(m.ProactiveItem).filter_by(user_id=self._user_id)
            if statuses is not None:
                q = q.filter(m.ProactiveItem.status.in_(list(statuses)))
            rows = q.order_by(m.ProactiveItem.id.asc()).all()
            return [from_jsonable(ProactiveItem, dict(r.payload)) for r in rows]
