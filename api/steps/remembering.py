"""Layer 2 on the live path: which memories come to mind for this message."""
from __future__ import annotations

import logging

from backend.layer2_memory import recall_memories
from backend.layer2_memory.schemas import ConversationMode, EmotionVector

logger = logging.getLogger("nova.api")

_NEIGHBOURS = 24
_SHORT = 6            # words; "it went badly" only means something next to what Nova just asked


def _cue(app, ctx) -> str:
    if len(ctx.message.split()) >= _SHORT:
        return ctx.message
    previous = app.messages.history(limit=1)
    if previous and previous[0]["role"] == "nova" and previous[0]["session_key"] == ctx.session_id:
        return f"{previous[0]['content'][-200:]}\n{ctx.message}"
    return ctx.message


def _candidates(app, ctx, cue: list[float]) -> list:
    """The nearest episodes by vector search; every episode when the index is absent, down or empty."""
    if app.vector_store is not None:
        try:
            hits = app.vector_store.query("episodic", cue, n_results=_NEIGHBOURS,
                                          where={"user_id": ctx.user_id})
            found = [app.memories.get_episodic(i) for i in hits]
            found = [m for m in found if m is not None and not m.is_deleted]
            if found:
                return found
        except Exception:
            logger.exception("vector search failed; scanning every memory instead")
    return app.memories.candidate_memories(ctx.user_id)


def recall(app, ctx) -> list:
    emotion = ctx.emotion_intent.primary_emotion
    try:
        cue = app.embedder.embed(_cue(app, ctx))
        return recall_memories(
            _candidates(app, ctx, cue), cue,
            EmotionVector(valence=emotion.valence, arousal=emotion.arousal, dominant_label=emotion.primary_label),
            ConversationMode(ctx.conversation_mode), ctx.now,
            min_semantic=app.setting("memory", "recall_min_semantic", 0.5),
            label=lambda then: app.clock.ago(then, ctx.now))
    except Exception:              # a reply without memories is worse than one with, better than none
        logger.exception("recall failed; replying from what is always known")
        return []
