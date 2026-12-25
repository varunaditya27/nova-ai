"""Layer 11 SC-2/SC-3 on the live path: noticing a crisis and answering it.

Two readers. The word patterns run first, on every message, waiting for nothing. Layer 3's model then
reads the same message properly, and can raise what the patterns missed or clear what they were
unsure about. Either way the decision is made in one place, ``crisis_classifier.evaluate``."""
from __future__ import annotations

import logging
from datetime import timedelta

from api.records import emotional_records, episodic_records
from api.transcript import earlier_lines
from backend.layer3_reasoning.packet_builder import CRISIS_THRESHOLD
from backend.layer11_safety import evaluate, generate_crisis_response
from backend.layer11_safety.schemas import CrisisTier

logger = logging.getLogger("nova.api")

_LOOKBACK = timedelta(days=30)
_UNSURE_THRESHOLD = 0.35          # how sure Layer 3 must be when the wording already worried us
_SAME_CRISIS = timedelta(hours=12)


def scan(app, ctx):
    episodes, moods = [], []
    try:
        since = ctx.now - _LOOKBACK
        episodes, moods = episodic_records(app, since), emotional_records(app, since)
    except Exception:
        logger.exception("longitudinal safety signals unavailable; reading the message alone")
    signal = evaluate(ctx.message, episodic_memories=episodes, emotional_records=moods,
                      now=app.clock.today(ctx.now))
    signal.user_id, signal.session_id, signal.detected_at = ctx.user_id, ctx.session_id, ctx.now
    return signal


def confirm(app, ctx):
    """The crisis signal Layer 3's reading calls for, or None."""
    first, reading = ctx.crisis_assessment, ctx.emotion_intent
    unsure = bool(getattr(first, "needs_confirmation", False)) or first is None
    confidence = reading.crisis_confidence if reading.primary_emotion.crisis_flag else 0.0
    if not reading.classifier_ok:                 # nobody could read it properly: err towards care
        worried = unsure
    else:
        worried = confidence > (_UNSURE_THRESHOLD if unsure else CRISIS_THRESHOLD)
    if not worried:
        return None
    signal = evaluate(ctx.message, now=app.clock.today(ctx.now), semantic_fn=lambda *_: {
        "tier": CrisisTier.TIER_2.value, "confidence": 1.0, "signal_types": ["layer3"]})
    signal.confidence = max(confidence, _UNSURE_THRESHOLD)
    signal.user_id, signal.session_id, signal.detected_at = ctx.user_id, ctx.session_id, ctx.now
    return signal


def escalate(app, ctx) -> str:
    last = app.safety.last_crisis_at(ctx.user_id)
    return generate_crisis_response(
        ctx.crisis_assessment.tier, region=app.setting("safety", "region", "india"),
        message=ctx.message, recent=earlier_lines(app, ctx, 6), kind=ctx.crisis_assessment.kind,
        follow_up=last is not None and ctx.now - last < _SAME_CRISIS,
        llm_fn=lambda system, prompt: app.write_text(system, prompt, max_tokens=160)).text
