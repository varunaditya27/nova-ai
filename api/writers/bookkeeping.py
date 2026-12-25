"""The small, model-free updates after a turn: memories that proved useful, how well Nova knows them,
how they like replies, and whether outreach landed."""
from __future__ import annotations

from api.clock import as_utc
from backend.layer1_input.schemas import InitiationType
from backend.layer2_memory import cosine_similarity
from backend.layer2_memory import reinforce as stronger
from backend.layer2_memory.schemas import AuditEvent, AuditEventType
from backend.layer6_proactivity.response_tracker import classify_response
from backend.layer9_output import update_format_profile
from infra.db.format_profile_store import PostgresFormatProfileStore


def reinforce(app, ctx) -> None:
    """A recalled memory the reply actually drew on gets stronger; an archived one comes back."""
    if not ctx.recalled_memories:
        return
    reply = app.embedder.embed(ctx.response_text)
    used_at = app.setting("memory", "reinforcement_similarity", 0.6)
    for scored in ctx.recalled_memories:
        memory = app.memories.get_episodic(scored.memory.memory_id)
        if memory is None or cosine_similarity(reply, memory.embedding) < used_at:
            continue
        signal = max(0.0, min(1.0, scored.effective_score))
        memory.S_current = min(2.0, stronger(memory.S_current, signal))
        memory.reinforcement_count += 1
        memory.is_archived = False
        app.memories.save_episodic(memory)
        app.audit.append(AuditEvent(
            user_id=ctx.user_id, timestamp=ctx.now, event_type=AuditEventType.MEMORY_REINFORCED,
            memory_id=memory.memory_id, session_id=ctx.session_id, score_at_event=round(signal, 4),
            reason="It came up in a reply", triggered_by="reinforce"))


def _format_profile(app, ctx) -> None:
    store = PostgresFormatProfileStore(app.session_factory, ctx.user_id)
    store.save(update_format_profile(store.load(), ctx.message))


def _outreach_response(app, ctx) -> None:
    """If what they just wrote answers something Nova sent first, remember how it went over."""
    if ctx.input_packet.initiation_type != InitiationType.RESPONSE_TO_CHECKIN.value:
        return
    sent = [i for i in app.queue.load(statuses=["sent"]) if i.sent_at]
    if sent:
        item = max(sent, key=lambda i: i.sent_at)
        response = classify_response(as_utc(item.sent_at), [(ctx.now, ctx.message)], now=ctx.now)
        item.status, item.user_engaged = "responded", True
        item.user_response_valence = response.response_valence
        app.queue.upsert(item)


def know_them_better(app, ctx) -> None:
    emotion = ctx.emotion_intent.primary_emotion
    app.relationship.record_turn(
        ctx.session_id or "default", user_message=ctx.message, emotional_intensity=emotion.intensity,
        had_vulnerability_moment=emotion.intensity > 0.6 and emotion.valence < 0)
    _format_profile(app, ctx)
    _outreach_response(app, ctx)
