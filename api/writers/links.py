"""What a moment answers. "I failed it" on its own names nothing, and a month on was not found by "how did my first exam
go?". The moment points at the thing they had been waiting on; it holds no words of it, so forgetting that takes them."""
from __future__ import annotations

from uuid import UUID


def answered_thread(app, ctx, answered: list):
    """The open thread this message settles: the one the note-taker named, else the one Nova had just asked about."""
    if answered:
        return answered[0]
    if not ctx.answers_outreach:
        return None
    asked = next((r["proactive_item_id"] for r in app.messages.history(limit=4) if r["proactive_item_id"]), "")
    return next((t for t in app.threads.get_all() if asked == f"thread-{t.thread_id}"), None)


def about(app, memory) -> str:
    if not memory.answers:
        return ""
    thread = next((t for t in app.threads.get_all() if t.thread_id == UUID(memory.answers)), None)
    return f" (this was about: {thread.summary})" if thread else ""
