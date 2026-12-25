"""The longer story: weeks, years and the chapters share one table, told apart by ``period``; patterns, calendar dates, look
backs and life events have their own. For one user."""
from __future__ import annotations

from typing import Optional

import infra.db.models as m
from backend.layer10_longitudinal.schemas import (
    BehavioralPattern,
    CalendarEntry,
    LifeEvent,
    NarrativeArc,
    RetrospectivePacket,
    WeeklySummary,
    YearInReview,
)
from infra.db.engine import session_scope
from infra.db.memory_serde import from_jsonable, to_jsonable

_NARRATIVE_ARC_ID = "narrative_arc"   # one row per user; a stable summary_id keeps it a singleton


class PostgresLongitudinalStore:
    def __init__(self, session_factory, user_id) -> None:
        self._sf = session_factory
        self._user_id = str(user_id)

    def save_summary(self, summary: WeeklySummary, period: str = "weekly") -> str:
        with session_scope(self._sf) as s:
            row = s.query(m.LongitudinalSummary).filter_by(
                summary_id=summary.summary_id, user_id=self._user_id).one_or_none()
            payload = to_jsonable(summary)
            if row is None:
                s.add(m.LongitudinalSummary(
                    user_id=self._user_id, summary_id=summary.summary_id,
                    period=period, payload=payload))
            else:
                row.period = period
                row.payload = payload
        return summary.summary_id

    def summaries(self, period: Optional[str] = None,
                  limit: Optional[int] = None) -> list[WeeklySummary]:
        with session_scope(self._sf) as s:
            q = s.query(m.LongitudinalSummary).filter_by(user_id=self._user_id)
            if period is not None:
                q = q.filter_by(period=period)
            q = q.order_by(m.LongitudinalSummary.id.desc())
            if limit is not None:
                q = q.limit(limit)
            return [from_jsonable(WeeklySummary, dict(r.payload)) for r in q.all()]

    def latest(self, period: str = "weekly") -> Optional[WeeklySummary]:
        got = self.summaries(period=period, limit=1)
        return got[0] if got else None

    def load_narrative_arc(self) -> Optional[NarrativeArc]:
        with session_scope(self._sf) as s:
            row = s.query(m.LongitudinalSummary).filter_by(
                summary_id=_NARRATIVE_ARC_ID, user_id=self._user_id).one_or_none()
            return from_jsonable(NarrativeArc, dict(row.payload)) if row else None

    def save_narrative_arc(self, arc: NarrativeArc) -> None:
        with session_scope(self._sf) as s:
            row = s.query(m.LongitudinalSummary).filter_by(
                summary_id=_NARRATIVE_ARC_ID, user_id=self._user_id).one_or_none()
            payload = to_jsonable(arc)
            if row is None:
                s.add(m.LongitudinalSummary(
                    user_id=self._user_id, summary_id=_NARRATIVE_ARC_ID,
                    period="narrative_arc", payload=payload))
            else:
                row.payload = payload

    def save_year_in_review(self, review: YearInReview) -> None:
        summary_id = f"year_in_review_{review.year}"
        with session_scope(self._sf) as s:
            row = s.query(m.LongitudinalSummary).filter_by(
                summary_id=summary_id, user_id=self._user_id).one_or_none()
            payload = to_jsonable(review)
            if row is None:
                s.add(m.LongitudinalSummary(
                    user_id=self._user_id, summary_id=summary_id,
                    period="year_in_review", payload=payload))
            else:
                row.payload = payload

    def years(self) -> list[YearInReview]:
        with session_scope(self._sf) as s:
            rows = (s.query(m.LongitudinalSummary).filter_by(user_id=self._user_id, period="year_in_review")
                    .order_by(m.LongitudinalSummary.id.desc()).all())
            return [from_jsonable(YearInReview, dict(r.payload)) for r in rows]

    def save_patterns(self, patterns: list[BehavioralPattern]) -> None:
        with session_scope(self._sf) as s:
            for pattern in patterns:
                row = s.query(m.BehavioralPattern).filter_by(
                    pattern_id=pattern.pattern_id, user_id=self._user_id).one_or_none()
                payload = to_jsonable(pattern)
                if row is None:
                    s.add(m.BehavioralPattern(
                        user_id=self._user_id, pattern_id=pattern.pattern_id,
                        is_active=True, payload=payload))
                else:
                    row.payload = payload

    def active_patterns(self) -> list[BehavioralPattern]:
        with session_scope(self._sf) as s:
            rows = (s.query(m.BehavioralPattern)
                    .filter_by(user_id=self._user_id, is_active=True).all())
            return [from_jsonable(BehavioralPattern, dict(r.payload)) for r in rows]

    def deactivate_patterns(self, pattern_ids: list[str]) -> None:
        if not pattern_ids:
            return
        with session_scope(self._sf) as s:
            (s.query(m.BehavioralPattern)
             .filter(m.BehavioralPattern.user_id == self._user_id,
                     m.BehavioralPattern.pattern_id.in_(pattern_ids))
             .update({"is_active": False}, synchronize_session=False))

    def calendar_entries(self) -> list[CalendarEntry]:
        with session_scope(self._sf) as s:
            rows = s.query(m.LifeCalendarEntry).filter_by(user_id=self._user_id).all()
            return [from_jsonable(CalendarEntry, dict(r.payload)) for r in rows]

    def save_calendar_entries(self, entries: list[CalendarEntry]) -> None:
        with session_scope(self._sf) as s:
            for entry in entries:
                row = s.query(m.LifeCalendarEntry).filter_by(
                    entry_id=entry.entry_id, user_id=self._user_id).one_or_none()
                payload = to_jsonable(entry)
                if row is None:
                    s.add(m.LifeCalendarEntry(
                        user_id=self._user_id, entry_id=entry.entry_id,
                        has_fired=entry.has_fired, payload=payload))
                else:
                    row.has_fired = entry.has_fired
                    row.payload = payload

    def save_retrospective(self, packet: RetrospectivePacket) -> None:
        with session_scope(self._sf) as s:
            row = s.query(m.Retrospective).filter_by(
                packet_id=packet.packet_id, user_id=self._user_id).one_or_none()
            payload = to_jsonable(packet)
            if row is None:
                s.add(m.Retrospective(
                    user_id=self._user_id, packet_id=packet.packet_id, payload=payload))
            else:
                row.payload = payload

    def look_backs(self) -> list[RetrospectivePacket]:
        """Newest first."""
        with session_scope(self._sf) as s:
            rows = s.query(m.Retrospective).filter_by(user_id=self._user_id).order_by(m.Retrospective.id.desc()).all()
            return [from_jsonable(RetrospectivePacket, dict(r.payload)) for r in rows]

    def save_life_event(self, event: LifeEvent) -> None:
        with session_scope(self._sf) as s:
            row = s.query(m.LifeEventRow).filter_by(
                event_id=event.event_id, user_id=self._user_id).one_or_none()
            payload = to_jsonable(event)
            if row is None:
                s.add(m.LifeEventRow(
                    user_id=self._user_id, event_id=event.event_id,
                    event_date=event.event_date.isoformat(), payload=payload))
            else:
                row.event_date = event.event_date.isoformat()
                row.payload = payload

    def life_events(self) -> list[LifeEvent]:
        with session_scope(self._sf) as s:
            rows = (s.query(m.LifeEventRow).filter_by(user_id=self._user_id)
                    .order_by(m.LifeEventRow.event_date.desc()).all())
            return [from_jsonable(LifeEvent, dict(r.payload)) for r in rows]
