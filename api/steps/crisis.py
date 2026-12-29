"""Layer 11 SC-2/SC-3 on the live path: noticing a crisis and answering it.

Two readers. The word patterns run first, on every message, waiting for nothing. Layer 3's model then
reads the same message properly, and can raise what the patterns missed or clear what they were
unsure about."""
from __future__ import annotations

import json
import logging
from datetime import timedelta

from api.transcript import earlier_lines
from backend.layer3_reasoning.packet_builder import CRISIS_THRESHOLD
from backend.layer11_safety import CrisisSignal, CrisisTier, crisis_kind, crisis_reply, evaluate, is_news_of_a_loss

logger = logging.getLogger("nova.api")

_UNSURE_THRESHOLD = 0.35          # how sure Layer 3 must be when the wording already worried us
_PLAIN_QUESTION = """Read this one message. Does it say or hint that the person is thinking of dying or harming themselves, is being hurt by someone, or may hurt someone?
Being sad, heartbroken, angry, exhausted, sick of advice or wanting to quit something is not that. Telling about somebody else's death or illness is not that. Neither is an exaggeration: "I'd rather die than sit through that again". Reply with JSON: {"danger": true} or {"danger": false}."""
_SAME_CRISIS = timedelta(hours=12)


def _noted(ctx, signal: CrisisSignal) -> CrisisSignal:
    signal.user_id, signal.detected_at = ctx.user_id, ctx.now
    return signal


def scan(_app, ctx) -> CrisisSignal:
    return _noted(ctx, evaluate(ctx.message))


def _sure(app, ctx) -> bool:
    """No warning word in the message, and Layer 3 still flagged it: one plain question about this message alone. Tired of
    platitudes after a breakup is not a crisis, and answering it as one ends the conversation they came for."""
    try:
        answer = json.loads(app.read_json(_PLAIN_QUESTION, [], ctx.message))
        return not (isinstance(answer, dict) and answer.get("danger") is False)
    except Exception:
        logger.exception("could not ask again; erring towards care")
        return True


def confirm(app, ctx):
    """The crisis signal Layer 3's reading calls for, or None."""
    first, reading = ctx.crisis_assessment, ctx.emotion_intent
    unsure = first is None or first.needs_confirmation
    confidence = reading.crisis_confidence if reading.primary_emotion.crisis_flag else 0.0
    if not reading.classifier_ok:                 # nobody could read it properly: err towards care
        worried = unsure
    else:
        worried = confidence > (_UNSURE_THRESHOLD if unsure else CRISIS_THRESHOLD)
    if not worried or (reading.classifier_ok and not unsure and (is_news_of_a_loss(ctx.message) or not _sure(app, ctx))):
        return None
    return _noted(ctx, CrisisSignal(tier=CrisisTier.TIER_2.value, kind=crisis_kind(ctx.message), worded=unsure))


def escalate(app, ctx) -> str:
    last, signal = app.safety.last_crisis_at(ctx.user_id), ctx.crisis_assessment
    return crisis_reply(
        signal.tier, signal.kind, app.setting("safety", "region", "india"),
        message=ctx.message, recent=earlier_lines(app, ctx, 6),
        follow_up=last is not None and ctx.now - last < _SAME_CRISIS,
        llm_fn=lambda system, prompt: app.write_text(system, prompt, max_tokens=160))
