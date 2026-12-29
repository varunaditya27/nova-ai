"""The permanent record of a turn: both messages, the session it belongs to, and any crisis."""
from __future__ import annotations

from api.echoes import project_echoes
from backend.layer2_memory.keeper_checks import worth_reading
from backend.layer11_safety.schemas import CrisisTier
from infra.db.safety_record_store import PostgresSafetyRecordStore
from infra.db.session_store import touch_session


def left_alone(ctx) -> bool:
    """A crisis in plain words is not material to mine. When only the model heard one, it may have heard wrong, and what they
    said must not be lost with it: a grandfather's death once was, and Nova asked how he was doing in hospital."""
    return ctx.crisis_active and ctx.crisis_assessment.worded


def write_messages(app, ctx) -> None:
    reading = ctx.emotion_intent                  # None when a crisis was answered before anything else ran
    felt = reading.primary_emotion if reading is not None and reading.classifier_ok else None
    ctx.user_message_id = app.messages.append(
        "user", ctx.message, session_key=ctx.session_id, created_at=ctx.now,
        emotion={"valence": felt.valence, "arousal": felt.arousal, "dominant_label": felt.primary_label} if felt else None,
        client_message_id=ctx.client_metadata.get("client_message_id"),
        unread=worth_reading(ctx.message) and not left_alone(ctx) or None)
    ctx.nova_message_id = app.messages.append(
        "nova", ctx.response_text, session_key=ctx.session_id, created_at=ctx.now,
        echoes=project_echoes(ctx.recalled_memories), mode=ctx.conversation_mode,
        crisis_active=ctx.crisis_active, left_alone=left_alone(ctx) if ctx.crisis_active else None,
        tool_invoked=ctx.tool_invoked)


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
