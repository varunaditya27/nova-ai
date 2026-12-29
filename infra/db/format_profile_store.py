"""Postgres-backed Layer-9 ``UserFormatProfile``: how this user likes replies to look."""
from __future__ import annotations

import infra.db.models as m
from backend.layer9_output.schemas import UserFormatProfile
from infra.db.engine import session_scope
from infra.db.memory_serde import from_jsonable, to_jsonable


class PostgresFormatProfileStore:
    def __init__(self, session_factory, user_id) -> None:
        self._sf = session_factory
        self._user_id = str(user_id)

    def load(self) -> UserFormatProfile:
        with session_scope(self._sf) as s:
            row = s.query(m.FormatProfile).filter_by(user_id=self._user_id).one_or_none()
            if row is None:
                return UserFormatProfile()
            return from_jsonable(UserFormatProfile, dict(row.payload))

    def save(self, profile: UserFormatProfile) -> None:
        with session_scope(self._sf) as s:
            row = s.query(m.FormatProfile).filter_by(user_id=self._user_id).one_or_none()
            payload = to_jsonable(profile)
            if row is None:
                s.add(m.FormatProfile(user_id=self._user_id, payload=payload))
            else:
                row.payload = payload
