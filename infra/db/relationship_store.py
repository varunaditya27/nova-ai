"""How well Nova and the user know each other, kept across turns.

There is no "end of conversation" event, so what the current sitting amounts to is kept beside the state and added
when the next one begins."""
from __future__ import annotations

import infra.db.models as m
from backend.layer4_persona.relationship import RelationshipState, grow, stage_for_sessions
from backend.layer4_persona.style_learning import learn_communication_style
from infra.db.engine import session_scope
from infra.db.memory_serde import from_jsonable, to_jsonable


class PostgresRelationshipStore:
    def __init__(self, session_factory, user_id) -> None:
        self._sf = session_factory
        self._user_id = str(user_id)

    def _row(self, s):
        return s.query(m.RelationshipState).filter_by(user_id=self._user_id).one_or_none()

    def _write(self, s, row, state: RelationshipState, payload: dict) -> None:
        if row is None:
            s.add(m.RelationshipState(user_id=self._user_id, stage=state.stage, payload=payload))
        else:
            row.stage, row.payload = state.stage, payload

    def load(self) -> RelationshipState:
        with session_scope(self._sf) as s:
            row = self._row(s)
            return from_jsonable(RelationshipState, dict(row.payload)) if row else RelationshipState()

    def save(self, state: RelationshipState) -> None:
        with session_scope(self._sf) as s:
            row = self._row(s)
            self._write(s, row, state, {**(row.payload if row else {}), **to_jsonable(state)})

    def record_turn(self, session_key: str, user_message: str = "", feeling: float = 0.0,
                    opened_up: bool = False) -> RelationshipState:
        """One more message from them. ``feeling``: how strong, 0 to 1. ``opened_up``: they told Nova something hard."""
        with session_scope(self._sf) as s:
            row = self._row(s)
            kept = dict(row.payload) if row else {}
            state = from_jsonable(RelationshipState, kept)
            sitting = kept.get("_sitting") or {}
            if sitting.get("key") != session_key:
                if sitting:
                    grow(state, messages=sitting["messages"], strongest_feeling=sitting["feeling"],
                         opened_up=sitting["opened_up"])
                sitting = {"key": session_key, "messages": 0, "feeling": 0.0, "opened_up": False}
                state.total_sessions += 1
            sitting = {"key": session_key, "messages": sitting["messages"] + 1,
                       "feeling": max(sitting["feeling"], feeling), "opened_up": sitting["opened_up"] or opened_up}
            state.total_messages_exchanged += 1
            state.stage = stage_for_sessions(state.total_sessions)
            learn_communication_style(state, user_message)
            self._write(s, row, state, {**to_jsonable(state), "_sitting": sitting})
            return state
