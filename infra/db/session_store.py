"""Sittings: one row per stretch of conversation."""
from __future__ import annotations

from datetime import datetime

import infra.db.models as m
from infra.db.engine import session_scope


def touch_session(session_factory, user_id, session_key: str, now: datetime) -> None:
    with session_scope(session_factory) as s:
        row = s.query(m.Session).filter_by(session_key=session_key).one_or_none()
        if row is None:
            s.add(m.Session(user_id=str(user_id), session_key=session_key, turn_count=1,
                            created_at=now, last_delivered_at=now))
        else:
            row.turn_count += 1
            row.last_delivered_at = now


def all_sessions(session_factory, user_id) -> list[tuple[str, int]]:
    with session_scope(session_factory) as s:
        rows = s.query(m.Session).filter_by(user_id=str(user_id)).order_by(m.Session.id).all()
        return [(r.session_key, r.turn_count) for r in rows]
