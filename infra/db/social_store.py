"""The people in their life: the graph (one row), what happened (one row each), what keeps happening (one row each)."""
from __future__ import annotations

from datetime import datetime
from typing import Optional

import infra.db.models as m
from backend.layer5_relationship.noticing import Observation
from backend.layer5_relationship.schemas import SocialEvent, SocialEventType, SocialGraph, SocialPattern
from infra.db.engine import session_scope
from infra.db.memory_serde import from_jsonable, to_jsonable


class PostgresSocialStore:
    def __init__(self, session_factory) -> None:
        self._sf = session_factory

    def load_graph(self, user_id) -> Optional[SocialGraph]:
        with session_scope(self._sf) as s:
            row = s.query(m.SocialGraph).filter_by(user_id=str(user_id)).one_or_none()
            return from_jsonable(SocialGraph, row.payload) if row else None

    def save_graph(self, graph: SocialGraph) -> None:
        with session_scope(self._sf) as s:
            row = s.query(m.SocialGraph).filter_by(user_id=str(graph.user_id)).one_or_none()
            payload = to_jsonable(graph)
            if row is None:
                s.add(m.SocialGraph(user_id=str(graph.user_id), payload=payload))
            else:
                row.payload = payload

    def save_event(self, user_id, event: SocialEvent) -> str:
        with session_scope(self._sf) as s:
            row = s.query(m.SocialEvent).filter_by(event_id=str(event.event_id)).one_or_none()
            if row is None:
                s.add(m.SocialEvent(
                    user_id=str(user_id), event_id=str(event.event_id),
                    person_id=str(event.person_id), payload=to_jsonable(event)))
            else:
                row.payload = to_jsonable(event)
        return event.event_id

    def recent_events(self, user_id, limit: int = 200) -> list[SocialEvent]:
        """Latest first."""
        with session_scope(self._sf) as s:
            rows = (s.query(m.SocialEvent).filter_by(user_id=str(user_id))
                    .order_by(m.SocialEvent.id.desc()).limit(limit).all())
            return [from_jsonable(SocialEvent, r.payload) for r in rows]

    def save_patterns(self, user_id, patterns: list[SocialPattern]) -> None:
        with session_scope(self._sf) as s:
            for pattern in patterns:
                row = (s.query(m.SocialPattern)
                       .filter_by(pattern_id=str(pattern.pattern_id)).one_or_none())
                payload = to_jsonable(pattern)
                if row is None:
                    s.add(m.SocialPattern(
                        user_id=str(user_id), pattern_id=str(pattern.pattern_id),
                        is_active=pattern.is_active, payload=payload))
                else:
                    row.is_active = pattern.is_active
                    row.payload = payload

    def active_patterns(self, user_id) -> list[SocialPattern]:
        with session_scope(self._sf) as s:
            rows = (s.query(m.SocialPattern)
                    .filter_by(user_id=str(user_id), is_active=True).all())
            return [from_jsonable(SocialPattern, r.payload) for r in rows]

    def settle(self, user_id, person_id: str) -> None:
        """They made up: every open fight with this person is over."""
        for event in self.recent_events(user_id):
            fight = event.event_type == SocialEventType.CONFLICT_ONSET.value
            if fight and event.person_id == person_id and not event.is_resolved:
                event.is_resolved = True
                self.save_event(user_id, event)

    def said_out_loud(self, user_id, seen: Observation, now: datetime) -> None:
        """Nova has brought it up, so she does not again."""
        if seen.pattern is not None:
            seen.pattern.surfaced_at = now
            self.save_patterns(user_id, [seen.pattern])
        if seen.event is not None:
            seen.event.asked_about = True
            self.save_event(user_id, seen.event)

    def forget_person(self, user_id, person_id: str) -> int:
        """Remove every event and pattern about someone. The graph is the caller's to save."""
        with session_scope(self._sf) as s:
            gone = s.query(m.SocialEvent).filter_by(user_id=str(user_id), person_id=str(person_id)).delete()
            for row in s.query(m.SocialPattern).filter_by(user_id=str(user_id)):
                if person_id in (row.payload or {}).get("person_ids_involved", []):
                    s.delete(row)
                    gone += 1
            return gone

    def forget_events(self, user_id, message_ids: set[str]) -> int:
        with session_scope(self._sf) as s:
            gone = [r for r in s.query(m.SocialEvent).filter_by(user_id=str(user_id))
                    if (r.payload or {}).get("source_message_id") in message_ids]
            for row in gone:
                s.delete(row)
            return len(gone)
