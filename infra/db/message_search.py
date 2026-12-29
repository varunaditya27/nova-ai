"""Finding things in the conversation itself: by exact words, by day, and by the words that matter in a question."""
from __future__ import annotations

import math
import re
from datetime import datetime
from typing import Optional

from sqlalchemy import func, or_

import infra.db.models as m
from infra.db.engine import session_scope

_COMMON = frozenset("""
a about after again all also am an and any are as at be because been before being but by can could day did do
does doing don down for from get go going good got had has have he her here him his how i if in into is it its
just know last let like lol long make me mentioned more my name need no not now of off ok on one or our out
people really recall remember said say she so some that the their them then there these they thing things
think this time to today told too up us use very want was way we well went were what when where which while
who why will with would yes you your tell talk talked talking much many lately recently currently nowadays
""".split())
_ROWS = 300
_WORDS = 8


def row_to_dict(r) -> dict:
    payload = dict(r.payload or {})
    return {
        "row_id": r.id, "message_id": r.message_id, "session_key": r.session_key,
        "role": r.role, "content": r.content, "created_at": r.created_at,
        "bookmarked": r.bookmarked, "is_milestone": r.is_milestone,
        "echoes": list(payload.get("echoes", [])),
        "bookmark_category": payload.get("bookmark_category"),
        "milestone_label": payload.get("milestone_label"),
        "mode": payload.get("mode"), "cognitive_system": payload.get("cognitive_system"),
        "crisis_active": payload.get("crisis_active", False),
        "left_alone": payload.get("left_alone", payload.get("crisis_active", False)),
        "tool_invoked": payload.get("tool_invoked", False),
        "proactive_item_id": payload.get("proactive_item_id"),
        "client_message_id": payload.get("client_message_id"),
        "redacted": payload.get("redacted", False),
        "emotion": payload.get("emotion"),
    }


def _contains(word: str):
    """LIKE, with its wildcards taken literally."""
    safe = word.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    return m.ConversationMessage.content.ilike(f"%{safe}%", escape="\\")


def telling_words(text: str) -> list[str]:
    """The words of a question that could be found in what was said back then, in their shortest useful form."""
    words = dict.fromkeys(w for w in re.findall(r"[^\W_]{3,}", text.lower()) if w not in _COMMON)
    return [re.sub(r"(?<=\w{4})(ing|ed|es|s)$", "", w) for w in words][:_WORDS]


class MessageSearch:
    """Mixed into ``PostgresMessageStore``, which provides ``_sf`` and ``_uid``."""

    def search(self, query: str = "", start: Optional[datetime] = None,
               end: Optional[datetime] = None, limit: int = 50) -> list[dict]:
        with session_scope(self._sf) as s:
            q = s.query(m.ConversationMessage).filter_by(user_id=self._uid)
            if query:
                q = q.filter(_contains(query))
            if start is not None:
                q = q.filter(m.ConversationMessage.created_at >= start)
            if end is not None:
                q = q.filter(m.ConversationMessage.created_at <= end)
            rows = q.order_by(m.ConversationMessage.id.desc()).limit(max(1, min(limit, 200))).all()
            return [row_to_dict(r) for r in rows]

    def in_sitting(self, session_key: str, after: int = 0) -> list[dict]:
        """One sitting's messages after a row, oldest first."""
        with session_scope(self._sf) as s:
            rows = (s.query(m.ConversationMessage).filter_by(user_id=self._uid, session_key=session_key)
                    .filter(m.ConversationMessage.id > after).order_by(m.ConversationMessage.id).all())
            return [row_to_dict(r) for r in rows]

    def first_of_each_sitting(self) -> dict[str, str]:
        """Session key -> the message that opened it, to open the conversation there."""
        row = m.ConversationMessage
        with session_scope(self._sf) as s:
            opened = s.query(func.min(row.id)).filter(row.user_id == self._uid).group_by(row.session_key)
            return dict(s.query(row.session_key, row.message_id).filter(row.id.in_(opened)).all())

    def said_about(self, text: str, before: datetime, limit: int = 3) -> list[dict]:
        """What the user said, word for word, that shares the rarest words with ``text``. Best first."""
        words = telling_words(text)
        if not words:
            return []
        with session_scope(self._sf) as s:
            theirs = (s.query(m.ConversationMessage).filter_by(user_id=self._uid, role="user")
                      .filter(m.ConversationMessage.created_at < before))
            rarity = {w: 1 / math.log(2 + n) for w in words if (n := theirs.filter(_contains(w)).count())}
            if not rarity:
                return []
            rows = (theirs.filter(or_(*(_contains(w) for w in rarity)))
                    .order_by(m.ConversationMessage.id.desc()).limit(_ROWS).all())
            found = [(sum(r for w, r in rarity.items() if w in row.content.lower()), row.id, row_to_dict(row))
                     for row in rows if not (row.payload or {}).get("redacted")]
        found.sort(key=lambda f: f[:2], reverse=True)
        return [row for score, _, row in found[:limit] if score >= found[0][0] * 0.6]
