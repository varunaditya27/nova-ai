"""Layer 3 orchestrator — assembles the EmotionIntentPacket (architecture doc §9, §12).

Makes the one shared model call, runs the six sub-components in order (SC-1..SC-4 are independent,
SC-5 synthesises them, SC-6 resolves the mode) and translates the structured result into the
plain-language instructions the generating model receives (§9.1). Layer 3 always emits a packet: a
degraded packet beats no packet, and ``classifier_ok=False`` tells the safety path that the model
never got to look.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable
from typing import Optional

from backend.layer3_reasoning.background_state import compute_background_state
from backend.layer3_reasoning.emotion_classifier import classify_emotion
from backend.layer3_reasoning.empathy_hypothesis import generate_empathy_hypothesis
from backend.layer3_reasoning.instruction_builder import (
    VALIDATION_NEEDS,
    construct_advice_gate,
    construct_response_instruction,
    pacing_for_mode,
)
from backend.layer3_reasoning.intent_classifier import classify_intent
from backend.layer3_reasoning.mismatch_detector import detect_mismatch
from backend.layer3_reasoning.mode_resolver import resolve_conversation_mode
from backend.layer3_reasoning.schemas import (
    BackgroundEmotionalState,
    ConversationMode,
    EmotionIntentPacket,
    EmpathyHypothesis,
    LLMClassificationOutput,
    MismatchResult,
)

logger = logging.getLogger(__name__)

CRISIS_THRESHOLD = 0.65


def _safe(fn, fallback):
    """Run a sub-component; on failure log it and use the fallback (architecture doc §12)."""
    try:
        return fn()
    except Exception:
        logger.exception("Layer 3 sub-component failed; using its fallback")
        return fallback


def build_emotion_intent_packet(
    message: str,
    *,
    implicit_intensity: float = 0.0,
    composite_prior: float = 0.0,
    prior_confidence: float = 0.0,
    prosody_estimate=None,
    signal_mismatch_flag: bool = False,
    episodic_memories=None,
    active_stressors=None,
    psychological_model=None,
    relationship_depth: float = 0.0,
    advice_frustration_count: int = 0,
    llm_fn: Optional[Callable[[str], LLMClassificationOutput]] = None,
    now=None,
) -> EmotionIntentPacket:
    """Run all six sub-components and assemble the read-only packet (architecture doc §9)."""
    start = time.perf_counter()
    episodic_memories = episodic_memories or []
    active_stressors = active_stressors or []

    # ── The one shared SC-1/SC-3 model call (architecture doc §14.2) ──────────
    reading = _safe(lambda: llm_fn(message), None) if llm_fn is not None else None

    # ── SC-1 Primary Emotion ──────────────────────────────────────────────────
    emotion = classify_emotion(
        reading, composite_prior=composite_prior, prior_confidence=prior_confidence,
        prosody_estimate=prosody_estimate)
    crisis_active = emotion.crisis_flag and emotion.crisis_confidence > CRISIS_THRESHOLD

    # ── SC-2 Background Emotional State ───────────────────────────────────────
    bes = _safe(
        lambda: compute_background_state(
            episodic_memories, active_stressors=active_stressors,
            psychological_model=psychological_model, now=now),
        BackgroundEmotionalState())

    # ── SC-3 Intent ───────────────────────────────────────────────────────────
    intent = classify_intent(message, reading, advice_frustration_count=advice_frustration_count)

    # ── SC-4 Mismatch ─────────────────────────────────────────────────────────
    mismatch = _safe(
        lambda: detect_mismatch(
            emotion, composite_prior, implicit_intensity, prosody_estimate,
            signal_mismatch_flag, message, bes, relationship_depth=relationship_depth),
        MismatchResult(mismatch_detected=False))

    # ── SC-5 Empathy Hypothesis ───────────────────────────────────────────────
    hypothesis = _safe(
        lambda: generate_empathy_hypothesis(
            emotion, bes, intent, mismatch, relationship_depth, psychological_model),
        EmpathyHypothesis(is_crisis=crisis_active))

    # ── SC-6 Conversation Mode ────────────────────────────────────────────────
    mode = _safe(
        lambda: resolve_conversation_mode(emotion, bes, intent, mismatch),
        ConversationMode.CASUAL.value)
    if crisis_active:
        mode = ConversationMode.CRISIS.value  # crisis is unconditional (§8.2)

    # ── Translate to LLM-facing instructions (§9.1) ───────────────────────────
    response_instruction, posture_instruction = construct_response_instruction(
        hypothesis, mode, mismatch)
    advice_gate = construct_advice_gate(hypothesis, intent.prefers_no_advice)
    pacing, thinking_pause = pacing_for_mode(mode)

    needs_validation_first = (
        intent.needs_validation or hypothesis.primary_need in VALIDATION_NEEDS)
    validation_instruction = (
        "Explicitly affirm that what they feel makes sense before doing anything else."
        if needs_validation_first else None)

    confidence_overall = min(
        emotion.confidence if emotion.confidence > 0 else 1.0,
        intent.intent_confidence if intent.intent_confidence > 0 else 1.0,
    )

    latency_ms = int((time.perf_counter() - start) * 1000)

    return EmotionIntentPacket(
        primary_emotion=emotion,
        background_state=bes,
        intent=intent,
        topic_domain=intent.topic_domain,
        prefers_no_advice=intent.prefers_no_advice,
        needs_validation_first=needs_validation_first,
        mismatch=mismatch,
        mismatch_response_posture=mismatch.mismatch_response_posture,
        empathy_hypothesis=hypothesis,
        conversation_mode=mode,
        crisis_active=crisis_active,
        crisis_type=emotion.crisis_type,
        crisis_confidence=emotion.crisis_confidence,
        response_instruction=response_instruction,
        emotional_posture_instruction=posture_instruction,
        validation_instruction=validation_instruction,
        advice_gate=advice_gate,
        suggested_response_pacing=pacing,
        suggested_thinking_pause_ms=thinking_pause,
        classification_latency_ms=latency_ms,
        classifier_ok=reading is not None,
        classification_confidence_overall=confidence_overall,
    )
