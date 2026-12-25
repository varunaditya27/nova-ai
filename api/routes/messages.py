"""Conversation log routes — the permanent thread + annotations (single-user).

`GET /messages` is the transcript the conversation screen loads (newest-first, paginated by `before`); search is
keyword + date. Bookmarks and milestones are per-message annotations (the vision docs' long-press
"Bookmark" / "Make Milestone"). All user-scoped.
"""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException

from api.dependencies import get_state
from api.forgetting import forget_message
from api.schemas import BookmarkIn, EchoOut, ForgottenOut, MessageOut, MilestoneIn

router = APIRouter(tags=["messages"])


def _iso(v):
    return v.isoformat() if v is not None and hasattr(v, "isoformat") else None


def _out(d: dict) -> MessageOut:
    return MessageOut(
        message_id=d["message_id"], cursor=d.get("row_id", 0), role=d["role"], content=d["content"],
        created_at=_iso(d.get("created_at")), session_key=d.get("session_key", "") or "",
        conversation_mode=d.get("mode"), crisis_active=bool(d.get("crisis_active")),
        tool_invoked=bool(d.get("tool_invoked")),
        echoes=[EchoOut(memory_id=e.get("memory_id"), summary=e.get("summary", ""), when=e.get("when"),
                        created_at=e.get("created_at")) for e in (d.get("echoes") or [])],
        bookmarked=bool(d.get("bookmarked")), bookmark_category=d.get("bookmark_category"),
        is_milestone=bool(d.get("is_milestone")), milestone_label=d.get("milestone_label"),
        from_nova_first=d["proactive_item_id"] is not None, redacted=d["redacted"])


def _parse_dt(s: Optional[str]) -> Optional[datetime]:
    if not s:
        return None
    try:
        return datetime.fromisoformat(s)
    except ValueError:
        raise HTTPException(status_code=422, detail=f"invalid datetime: {s!r}")


@router.get("/messages", response_model=list[MessageOut])
def list_messages(limit: int = 50, before: Optional[int] = None, state=Depends(get_state)):
    return [_out(d) for d in state.messages.history(limit=limit, before_id=before)]


@router.get("/messages/search", response_model=list[MessageOut])
def search_messages(q: str = "", start: Optional[str] = None, end: Optional[str] = None,
                    limit: int = 50, state=Depends(get_state)):
    rows = state.messages.search(query=q, start=_parse_dt(start), end=_parse_dt(end), limit=limit)
    return [_out(d) for d in rows]


@router.post("/messages/{message_id}/bookmark", response_model=MessageOut)
def bookmark_message(message_id: str, body: BookmarkIn, state=Depends(get_state)):
    st = state.messages
    if not st.set_bookmark(message_id, True, category=body.category):
        raise HTTPException(status_code=404, detail="message not found")
    return _out(st.get(message_id))


@router.delete("/messages/{message_id}/bookmark", response_model=MessageOut)
def unbookmark_message(message_id: str, state=Depends(get_state)):
    st = state.messages
    if not st.set_bookmark(message_id, False):
        raise HTTPException(status_code=404, detail="message not found")
    return _out(st.get(message_id))


@router.get("/bookmarks", response_model=list[MessageOut])
def list_bookmarks(category: Optional[str] = None, state=Depends(get_state)):
    return [_out(d) for d in state.messages.list_bookmarks(category=category)]


@router.post("/messages/{message_id}/milestone", response_model=MessageOut)
def make_milestone(message_id: str, body: MilestoneIn, state=Depends(get_state)):
    st = state.messages
    if not st.set_milestone(message_id, True, label=body.label):
        raise HTTPException(status_code=404, detail="message not found")
    return _out(st.get(message_id))


@router.delete("/messages/{message_id}/milestone", response_model=MessageOut)
def unmake_milestone(message_id: str, state=Depends(get_state)):
    st = state.messages
    if not st.set_milestone(message_id, False):
        raise HTTPException(status_code=404, detail="message not found")
    return _out(st.get(message_id))


@router.delete("/messages/{message_id}", response_model=ForgottenOut)
def forget_exchange(message_id: str, state=Depends(get_state)):
    """Take one exchange out of the conversation, and whatever Nova took from it."""
    receipt = forget_message(state, message_id)
    if receipt is None:
        raise HTTPException(status_code=404, detail="message not found")
    return ForgottenOut(receipt=receipt)


@router.get("/milestones", response_model=list[MessageOut])
def list_milestones(state=Depends(get_state)):
    return [_out(d) for d in state.messages.list_milestones()]
