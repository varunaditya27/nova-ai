"""Postgres-backed conversation message log — the single permanent thread.

Persists every turn-half (user + nova) so the chat UI can load history, search, and annotate. One
user-scoped thread; ordering + pagination is by the monotonic row ``id`` (stable, gap-free cursor).
Returns plain dicts (messages have no backend domain type); the API projects them to ``MessageOut``.
"""
from __future__ import annotations

import uuid
from datetime import datetime
from typing import Optional

import infra.db.models as m
from infra.db.engine import session_scope
from infra.db.message_signals import MessageSignals


def _row_to_dict(r) -> dict:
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
        "tool_invoked": payload.get("tool_invoked", False),
        "proactive_item_id": payload.get("proactive_item_id"),
        "client_message_id": payload.get("client_message_id"),
        "redacted": payload.get("redacted", False),
    }


class PostgresMessageStore(MessageSignals):
    def __init__(self, session_factory, user_id) -> None:
        self._sf = session_factory
        self._uid = str(user_id)

    def append(self, role: str, content: str, *, session_key: str = "",
               created_at: Optional[datetime] = None, echoes=None, **meta) -> str:
        message_id = uuid.uuid4().hex
        payload = {k: v for k, v in meta.items() if v is not None}
        if echoes:
            payload["echoes"] = list(echoes)
        with session_scope(self._sf) as s:
            row = m.ConversationMessage(
                user_id=self._uid, message_id=message_id, session_key=str(session_key or ""),
                role=role, content=content or "", payload=payload)
            if created_at is not None:
                row.created_at = created_at
            s.add(row)
        return message_id

    def history(self, limit: int = 50, before_id: Optional[int] = None) -> list[dict]:
        """Newest-first page; pass the oldest ``row_id`` you have as ``before_id`` to page back."""
        with session_scope(self._sf) as s:
            q = s.query(m.ConversationMessage).filter_by(user_id=self._uid)
            if before_id is not None:
                q = q.filter(m.ConversationMessage.id < before_id)
            rows = q.order_by(m.ConversationMessage.id.desc()).limit(max(1, min(limit, 200))).all()
            return [_row_to_dict(r) for r in rows]

    def last_was_outreach(self) -> bool:
        """Whether the newest message is one Nova sent unprompted, so what comes next answers it."""
        latest = self.history(limit=1)
        return bool(latest) and latest[0]["proactive_item_id"] is not None

    def redact(self, message_ids, text: str) -> int:
        """Replace what these messages said, everywhere this store keeps it (forgetting reaches the
        transcript). The row stays, so the conversation keeps its shape."""
        with session_scope(self._sf) as s:
            rows = (s.query(m.ConversationMessage).filter(
                m.ConversationMessage.user_id == self._uid,
                m.ConversationMessage.message_id.in_(list(message_ids))).all())
            for row in rows:
                row.content, row.bookmarked, row.is_milestone = text, False, False
                row.payload = {"redacted": True}
            return len(rows)

    def redact_outreach(self, item_id: str, text: str) -> int:
        """A message Nova sent first because of something since forgotten."""
        with session_scope(self._sf) as s:
            ids = [r.message_id for r in s.query(m.ConversationMessage).filter_by(user_id=self._uid, role="nova")
                   if (r.payload or {}).get("proactive_item_id") == item_id]
        return self.redact(ids, text) if ids else 0

    def _reply_to(self, s, row) -> Optional[m.ConversationMessage]:
        nxt = (s.query(m.ConversationMessage).filter_by(user_id=self._uid)
               .filter(m.ConversationMessage.id > row.id).order_by(m.ConversationMessage.id).first())
        return nxt if nxt is not None and nxt.role == "nova" else None

    def redact_exchange(self, message_ids, text: str) -> int:
        """Redact these messages of the user's and what Nova answered to each."""
        with session_scope(self._sf) as s:
            rows = (s.query(m.ConversationMessage).filter_by(user_id=self._uid)
                    .filter(m.ConversationMessage.message_id.in_(list(message_ids))).all())
            replies = [self._reply_to(s, r) for r in rows if r.role == "user"]
            ids = {r.message_id for r in [*rows, *replies] if r is not None}
        return self.redact(ids, text)

    def answered_by(self, message_id: str) -> Optional[str]:
        """The user message a reply of Nova's answers."""
        with session_scope(self._sf) as s:
            row = s.query(m.ConversationMessage).filter_by(user_id=self._uid, message_id=message_id).one()
            before = (s.query(m.ConversationMessage).filter_by(user_id=self._uid)
                      .filter(m.ConversationMessage.id < row.id).order_by(m.ConversationMessage.id.desc()).first())
            return before.message_id if before is not None and before.role == "user" \
                and not (row.payload or {}).get("proactive_item_id") else None

    def find_turn(self, client_message_id: str) -> Optional[dict]:
        """Nova's answer to a message this client already sent, so a retry gets the same one."""
        recent = self.history(limit=20)
        return next((recent[n - 1] for n, row in enumerate(recent) if n > 0
                     and row["client_message_id"] == client_message_id and recent[n - 1]["role"] == "nova"), None)

    def drop_echo(self, memory_id: str) -> None:
        """Remove a forgotten memory from the "what this brought back" notes on Nova's replies."""
        with session_scope(self._sf) as s:
            for row in s.query(m.ConversationMessage).filter_by(user_id=self._uid, role="nova"):
                echoes = (row.payload or {}).get("echoes") or []
                kept = [e for e in echoes if e.get("memory_id") != str(memory_id)]
                if len(kept) != len(echoes):
                    row.payload = {**row.payload, "echoes": kept}

    def search(self, query: str = "", start: Optional[datetime] = None,
               end: Optional[datetime] = None, limit: int = 50) -> list[dict]:
        with session_scope(self._sf) as s:
            q = s.query(m.ConversationMessage).filter_by(user_id=self._uid)
            if query:
                # Escape LIKE wildcards so a literal % or _ in the query matches literally.
                safe = query.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
                q = q.filter(m.ConversationMessage.content.ilike(f"%{safe}%", escape="\\"))
            if start is not None:
                q = q.filter(m.ConversationMessage.created_at >= start)
            if end is not None:
                q = q.filter(m.ConversationMessage.created_at <= end)
            rows = q.order_by(m.ConversationMessage.id.desc()).limit(max(1, min(limit, 200))).all()
            return [_row_to_dict(r) for r in rows]

    def get(self, message_id: str) -> Optional[dict]:
        with session_scope(self._sf) as s:
            r = s.query(m.ConversationMessage).filter_by(
                user_id=self._uid, message_id=message_id).one_or_none()
            return _row_to_dict(r) if r is not None else None

    def _set_flag(self, message_id: str, *, bookmarked=None, is_milestone=None,
                  category=None, label=None) -> bool:
        with session_scope(self._sf) as s:
            r = s.query(m.ConversationMessage).filter_by(
                user_id=self._uid, message_id=message_id).one_or_none()
            if r is None:
                return False
            payload = dict(r.payload or {})
            if bookmarked is not None:
                r.bookmarked = bookmarked
                payload["bookmark_category"] = category if bookmarked else None
            if is_milestone is not None:
                r.is_milestone = is_milestone
                payload["milestone_label"] = label if is_milestone else None
            r.payload = payload
            return True

    def set_bookmark(self, message_id: str, bookmarked: bool, category: Optional[str] = None) -> bool:
        return self._set_flag(message_id, bookmarked=bookmarked, category=category)

    def set_milestone(self, message_id: str, is_milestone: bool, label: Optional[str] = None) -> bool:
        return self._set_flag(message_id, is_milestone=is_milestone, label=label)

    def list_bookmarks(self, category: Optional[str] = None, limit: int = 100) -> list[dict]:
        with session_scope(self._sf) as s:
            q = s.query(m.ConversationMessage).filter_by(user_id=self._uid, bookmarked=True)
            rows = q.order_by(m.ConversationMessage.id.desc()).limit(limit).all()
            out = [_row_to_dict(r) for r in rows]
        return [d for d in out if category is None or d["bookmark_category"] == category]

    def list_milestones(self, limit: int = 100) -> list[dict]:
        with session_scope(self._sf) as s:
            rows = (s.query(m.ConversationMessage)
                    .filter_by(user_id=self._uid, is_milestone=True)
                    .order_by(m.ConversationMessage.id.asc()).limit(limit).all())
            return [_row_to_dict(r) for r in rows]

    def count(self) -> int:
        with session_scope(self._sf) as s:
            return s.query(m.ConversationMessage).filter_by(user_id=self._uid).count()

    def first(self) -> Optional[dict]:
        with session_scope(self._sf) as s:
            r = (s.query(m.ConversationMessage).filter_by(user_id=self._uid)
                 .order_by(m.ConversationMessage.id.asc()).first())
            return _row_to_dict(r) if r is not None else None

    def last_message_meta(self) -> Optional[tuple[datetime, str]]:
        """(created_at, session_key) of the newest message in the thread, or None if empty."""
        with session_scope(self._sf) as s:
            r = (s.query(m.ConversationMessage).filter_by(user_id=self._uid)
                 .order_by(m.ConversationMessage.id.desc()).first())
            return (r.created_at, r.session_key) if r is not None else None

    def last_interaction_at(self) -> Optional[datetime]:
        latest = self.last_message_meta()
        return latest[0] if latest else None
