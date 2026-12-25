"""The permanent record of a turn: both messages, the session it belongs to, and any crisis."""
from __future__ import annotations

from dataclasses import asdict

from api.echoes import project_echoes
from backend.layer11_safety.schemas import CrisisTier
from infra.db.safety_record_store import PostgresSafetyRecordStore
from infra.db.session_store import touch_session


def write_messages(app, ctx) -> None:
    emotion = getattr(ctx.emotion_intent, "emotion_vector", None)
    read = getattr(ctx.emotion_intent, "classifier_ok", False)
    ctx.user_message_id = app.messages.append(
        "user", ctx.message, session_key=ctx.session_id, created_at=ctx.now,
        emotion=asdict(emotion) if read and emotion else None,
        client_message_id=ctx.client_metadata.get("client_message_id"))
    ctx.nova_message_id = app.messages.append(
        "nova", ctx.response_text, session_key=ctx.session_id, created_at=ctx.now,
        echoes=project_echoes(ctx.recalled_memories), mode=ctx.conversation_mode,
        crisis_active=ctx.crisis_active, crisis_tier=ctx.crisis_tier, tool_invoked=ctx.tool_invoked)


def write_session(app, ctx) -> None:
    touch_session(app.session_factory, ctx.user_id, ctx.session_id or "default", ctx.now)


def write_safety(app, ctx) -> None:
    """The event itself, and a tamper-evident entry that stores a digest and never the words."""
    signal = ctx.crisis_assessment
    if signal is None or signal.tier == CrisisTier.NONE.value:
        return
    app.safety.record(signal)
    PostgresSafetyRecordStore(app.session_factory, ctx.user_id).append(
        "crisis_signal_detected", detail=f"tier={signal.tier}", tier=signal.tier,
        session_id=ctx.session_id, content=f"{ctx.message}\n{ctx.response_text}", now=ctx.now)


def close_loops(_app, ctx) -> None:
    """What the reply brought up counts as brought up only now that there is a reply."""
    for done in ctx.surfaced:
        done()
