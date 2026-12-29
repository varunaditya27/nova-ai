"""Sittings: one row per stretch of conversation, with Nova's note of what it was about."""
from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime
from typing import Optional

import infra.db.models as m
from infra.db.engine import session_scope

_WRITE_AGAIN = -1              # in place of how far a note reaches: it was taken back


@dataclass(frozen=True)
class Sitting:
    key: str
    turns: int
    began: datetime
    ended: datetime
    note: str
    noted_through: int


def _sitting(row) -> Sitting:
    return Sitting(row.session_key, row.turn_count, row.created_at, row.last_delivered_at or row.created_at,
                   row.note, row.noted_through)


def touch_session(session_factory, user_id, session_key: str, now: datetime) -> None:
    with session_scope(session_factory) as s:
        row = s.query(m.Session).filter_by(session_key=session_key).one_or_none()
        if row is None:
            s.add(m.Session(user_id=str(user_id), session_key=session_key, turn_count=1,
                            created_at=now, last_delivered_at=now))
        else:
            row.turn_count += 1
            row.last_delivered_at = now


class Sittings:
    def __init__(self, session_factory, user_id) -> None:
        self._sf, self._uid = session_factory, str(user_id)

    def _rows(self, s):
        return s.query(m.Session).filter_by(user_id=self._uid)

    def get(self, key: str) -> Optional[Sitting]:
        with session_scope(self._sf) as s:
            row = self._rows(s).filter_by(session_key=key).one_or_none()
            return _sitting(row) if row is not None else None

    def latest(self, limit: int) -> list[Sitting]:
        with session_scope(self._sf) as s:
            return [_sitting(r) for r in self._rows(s).order_by(m.Session.last_delivered_at.desc()).limit(limit)]

    def noted(self, *, start: Optional[datetime] = None, end: Optional[datetime] = None, but: str = "",
              limit: int = 3) -> list[Sitting]:
        """The latest sittings that have a note, newest first."""
        with session_scope(self._sf) as s:
            q = self._rows(s).filter(m.Session.note != "", m.Session.session_key != but)
            if start is not None:
                q = q.filter(m.Session.last_delivered_at >= start)
            if end is not None:
                q = q.filter(m.Session.created_at <= end)
            return [_sitting(r) for r in q.order_by(m.Session.last_delivered_at.desc()).limit(limit)]

    def to_note(self, after: datetime, before: datetime) -> list[Sitting]:
        """Over by ``before``, and either recent or waiting to be written again, however old."""
        with session_scope(self._sf) as s:
            q = self._rows(s).filter(m.Session.last_delivered_at < before,
                                     (m.Session.last_delivered_at >= after) | (m.Session.noted_through == _WRITE_AGAIN))
            return [_sitting(r) for r in q.order_by(m.Session.last_delivered_at)]

    def write(self, key: str, note: str, noted_through: int) -> None:
        with session_scope(self._sf) as s:
            self._rows(s).filter_by(session_key=key).update({"note": note, "noted_through": noted_through})

    def unwrite(self, keys: Iterable[str]) -> int:
        """Something in these was forgotten: the note goes, and is written again from what is left. So does the one after,
        because it was written with this one in view."""
        with session_scope(self._sf) as s:
            order = [key for (key,) in self._rows(s).order_by(m.Session.created_at).with_entities(m.Session.session_key)]
            named = set(keys)
            reached = {*named, *(after for key, after in zip(order, order[1:]) if key in named)}
            q = self._rows(s).filter(m.Session.session_key.in_(reached), m.Session.note != "")
            return q.update({"note": "", "noted_through": _WRITE_AGAIN}, synchronize_session=False)
