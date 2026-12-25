"""Postgres-backed append-only safety log for Layer-11 crisis assessments.

Records each meaningful ``CrisisSignal`` as a ``safety_event`` row (JSONB payload); never mutates
existing rows. ``recent`` feeds the (deferred) SC-4 dependency monitor.
"""
from __future__ import annotations

import infra.db.models as m
from backend.layer11_safety.schemas import CrisisSignal
from infra.db.engine import session_scope
from infra.db.memory_serde import from_jsonable, to_jsonable


class PostgresSafetyLog:
    def __init__(self, session_factory) -> None:
        self._sf = session_factory

    def record(self, signal: CrisisSignal) -> None:
        with session_scope(self._sf) as s:
            s.add(m.SafetyEvent(user_id=str(signal.user_id or ""), tier=signal.tier,
                                payload=to_jsonable(signal)))

    def recent(self, user_id, limit: int = 20) -> list[CrisisSignal]:
        with session_scope(self._sf) as s:
            rows = (s.query(m.SafetyEvent).filter_by(user_id=str(user_id))
                    .order_by(m.SafetyEvent.id.desc()).limit(limit).all())
            return [from_jsonable(CrisisSignal, r.payload) for r in rows]

    def last_crisis_at(self, user_id):
        """When a reply was last replaced by the crisis protocol, or None."""
        with session_scope(self._sf) as s:
            row = (s.query(m.SafetyEvent)
                   .filter(m.SafetyEvent.user_id == str(user_id), m.SafetyEvent.tier.in_(["tier_1", "tier_2"]))
                   .order_by(m.SafetyEvent.id.desc()).first())
            return from_jsonable(CrisisSignal, row.payload).detected_at if row else None
