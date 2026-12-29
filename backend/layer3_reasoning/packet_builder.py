"""Layer 3 in order: one model call, then feeling, the last two weeks, intent, the gap between words and signs,
the stance, and the kind of moment. Always returns a packet; ``classifier_ok`` is False when the model never
got to look, which the safety path needs to know."""

from __future__ import annotations

import logging
from collections.abc import Callable
from datetime import datetime

from backend.layer3_reasoning.background_state import compute_background_state
from backend.layer3_reasoning.emotion_classifier import classify_emotion
from backend.layer3_reasoning.intent_classifier import classify_intent
from backend.layer3_reasoning.mode_resolver import CRISIS_THRESHOLD, resolve_conversation_mode
from backend.layer3_reasoning.posture import choose_posture, instruction
from backend.layer3_reasoning.schemas import EmotionIntentPacket, ModelReading
from backend.layer3_reasoning.stated_vs_felt import compare

__all__ = ["CRISIS_THRESHOLD", "build_emotion_intent_packet"]

logger = logging.getLogger(__name__)


def build_emotion_intent_packet(message: str, *, now: datetime, llm_fn: Callable[[str], ModelReading],
                                vulnerability: float = 0.0, moods=(), active_stressors=(),
                                closeness: float = 0.0) -> EmotionIntentPacket:
    try:
        reading = llm_fn(message)
    except Exception:
        logger.exception("the model could not read this message")
        reading = None
    emotion = classify_emotion(reading, vulnerability)
    background = compute_background_state(moods, now, active_stressors)
    intent = classify_intent(message, reading)
    gap = compare(message, emotion, background, vulnerability, closeness)
    return EmotionIntentPacket(
        primary_emotion=emotion, background_state=background, intent=intent,
        conversation_mode=resolve_conversation_mode(emotion, background, intent, gap),
        crisis_confidence=emotion.crisis_confidence,
        response_instruction=instruction(choose_posture(emotion, background, intent, gap), gap),
        classifier_ok=reading is not None)
