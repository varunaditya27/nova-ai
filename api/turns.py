"""One turn, from a request to a finished reply: shared by ``/chat`` and ``/chat/stream``.

Turns run one at a time. Two tabs, or an impatient second send, would otherwise answer each other's
context; and a client that retries after a dropped connection gets the answer it missed, not a second
one."""
from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Optional

from api.echoes import project_echoes
from api.schemas import ChatRequest
from api.session_resolver import resolve_session_id

_SIGNALS = ("user_typing_started_at", "deletion_occurred", "deletion_count", "peak_draft_length_chars",
            "final_draft_length_chars", "is_burst", "burst_count", "client_message_id")


@dataclass
class Reply:
    text: str
    session_id: str
    message_id: Optional[str]
    mode: str
    crisis_active: bool = False
    crisis_tier: Optional[str] = None
    tool_invoked: bool = False
    echoes: list = field(default_factory=list)


def take_turn(app, req: ChatRequest) -> Reply:
    """Raises ``TurnFailed`` when Nova could not answer; nothing is stored in that case."""
    with app.turn_lock:
        if req.client_message_id:
            seen = app.messages.find_turn(req.client_message_id)
            if seen is not None:
                return Reply(text=seen["content"], session_id=seen["session_key"], message_id=seen["message_id"],
                             mode=seen["mode"] or "casual", crisis_active=seen["crisis_active"],
                             tool_invoked=seen["tool_invoked"], echoes=seen["echoes"])
        session_id = resolve_session_id(app, req.session_id)
        ctx = app.orchestrator.run_turn(
            app.default_user_id, req.message.strip(), now=datetime.now(UTC), session_id=session_id,
            client_metadata={name: getattr(req, name) for name in _SIGNALS})
    return Reply(text=ctx.response_text, session_id=session_id, message_id=ctx.nova_message_id,
                 mode=ctx.conversation_mode, crisis_active=ctx.crisis_active, crisis_tier=ctx.crisis_tier,
                 tool_invoked=ctx.tool_invoked, echoes=project_echoes(ctx.recalled_memories))
