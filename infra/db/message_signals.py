"""What the message log says about rhythm and mood: the read-only, aggregate half of the store."""
from __future__ import annotations

from collections import Counter
from datetime import UTC, datetime, tzinfo
from typing import NamedTuple, Optional

from sqlalchemy import func

import infra.db.models as m
from backend.layer2_memory.schemas import EmotionVector
from infra.db.engine import session_scope


class Mood(NamedTuple):
    """How one message read, in the shape the mood readers expect of an episode."""
    created_at: datetime
    emotion_vector: EmotionVector


def _utc(moment: datetime) -> datetime:
    return moment if moment.tzinfo else moment.replace(tzinfo=UTC)


class MessageSignals:
    """Mixed into ``PostgresMessageStore``, which provides ``_sf`` and ``_uid``."""

    def last_from(self, role: str, session_key: Optional[str] = None) -> Optional[datetime]:
        """When ``role`` last said something (in one session, or ever)."""
        with session_scope(self._sf) as s:
            q = s.query(m.ConversationMessage).filter_by(user_id=self._uid, role=role)
            if session_key is not None:
                q = q.filter_by(session_key=session_key)
            r = q.order_by(m.ConversationMessage.id.desc()).first()
            return r.created_at if r is not None else None

    def said_between(self, start: datetime, end: datetime) -> list[str]:
        """What the user wrote, oldest first."""
        with session_scope(self._sf) as s:
            rows = (s.query(m.ConversationMessage.content).filter_by(user_id=self._uid, role="user")
                    .filter(m.ConversationMessage.created_at >= start, m.ConversationMessage.created_at < end)
                    .order_by(m.ConversationMessage.id).all())
            return [content for (content,) in rows]

    def outreach_after(self, row_id: int) -> list[dict]:
        """Messages Nova sent unprompted after ``row_id``, oldest first (the live push channel)."""
        fresh = [r for r in self.history(limit=20) if r["row_id"] > row_id and r["proactive_item_id"]]
        return fresh[::-1]

    def moods_since(self, since: datetime) -> list[Mood]:
        """Layer 3's reading of each message the user sent since then, oldest first."""
        with session_scope(self._sf) as s:
            rows = (s.query(m.ConversationMessage.created_at, m.ConversationMessage.payload)
                    .filter_by(user_id=self._uid, role="user")
                    .filter(m.ConversationMessage.created_at >= since)
                    .order_by(m.ConversationMessage.id).all())
        return [Mood(_utc(at), EmotionVector(**payload["emotion"]))
                for at, payload in rows if (payload or {}).get("emotion")]

    def sessions_since(self, since: datetime) -> list[tuple[str, datetime, datetime]]:
        """(session key, first message, last message) per sitting."""
        with session_scope(self._sf) as s:
            row = m.ConversationMessage
            rows = (s.query(row.session_key, func.min(row.created_at), func.max(row.created_at))
                    .filter(row.user_id == self._uid, row.role == "user", row.created_at >= since)
                    .group_by(row.session_key).all())
        return sorted(((key, _utc(a), _utc(b)) for key, a, b in rows), key=lambda t: t[1])

    def day_activity(self, start: datetime, end: datetime, zone: tzinfo) -> dict[str, int]:
        """Messages per local day (``YYYY-MM-DD``) for the calendar."""
        with session_scope(self._sf) as s:
            rows = (s.query(m.ConversationMessage.created_at)
                    .filter(m.ConversationMessage.user_id == self._uid,
                            m.ConversationMessage.created_at >= start, m.ConversationMessage.created_at <= end).all())
        return dict(Counter(_utc(at).astimezone(zone).date().isoformat() for (at,) in rows))
