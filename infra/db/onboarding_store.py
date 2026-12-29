"""Postgres-backed Layer-13 state: which sittings have been counted, what has been asked, and whether
they are still new. One row per user."""
from __future__ import annotations

import infra.db.models as m
from infra.db.engine import session_scope


class PostgresOnboardingStore:
    def __init__(self, session_factory, user_id) -> None:
        self._sf = session_factory
        self._user_id = str(user_id)

    def _row(self, s):
        return s.query(m.OnboardingState).filter_by(user_id=self._user_id).one_or_none()

    def _change(self, edit) -> None:
        with session_scope(self._sf) as s:
            row = self._row(s)
            if row is None:
                row = m.OnboardingState(user_id=self._user_id, cold_start_active=True, payload={})
                s.add(row)
            payload = dict(row.payload or {})
            edit(row, payload)
            row.payload = payload

    def state(self) -> dict:
        with session_scope(self._sf) as s:
            row = self._row(s)
            payload = dict(row.payload or {}) if row else {}
            return {"cold_start_active": row.cold_start_active if row else True,
                    "session_index": len(payload.get("counted_session_keys", [])),
                    "asked": list(payload.get("asked", [])),
                    "asked_in": list(payload.get("asked_in", []))}

    def record_turn(self, session_key: str) -> None:
        def edit(_row, payload):
            counted = payload.get("counted_session_keys", [])
            if session_key not in counted:
                payload["counted_session_keys"] = [*counted, session_key]
        self._change(edit)

    def record_question(self, session_key: str, about: str) -> None:
        def edit(_row, payload):
            payload["asked"] = [*payload.get("asked", []), about]
            payload["asked_in"] = [*payload.get("asked_in", []), session_key]
        self._change(edit)

    def settle(self) -> None:
        def edit(row, _payload):
            row.cold_start_active = False
        self._change(edit)
