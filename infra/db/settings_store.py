"""The user's own choices: whether and when Nova may write first."""
from __future__ import annotations

import infra.db.models as m
from infra.db.engine import session_scope


class PostgresSettings:
    def __init__(self, session_factory, user_id) -> None:
        self._sf = session_factory
        self._uid = str(user_id)

    def get(self, name: str, default):
        with session_scope(self._sf) as s:
            row = s.query(m.UserSetting).filter_by(user_id=self._uid, name=name).one_or_none()
            return row.payload["value"] if row is not None else default

    def set(self, name: str, value) -> None:
        with session_scope(self._sf) as s:
            row = s.query(m.UserSetting).filter_by(user_id=self._uid, name=name).one_or_none()
            if row is None:
                s.add(m.UserSetting(user_id=self._uid, name=name, payload={"value": value}))
            else:
                row.payload = {"value": value}
