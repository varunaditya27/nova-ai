"""SC-1 — Primary Emotion Classifier (architecture doc §3).

Turns the shared SC-1/SC-3 model reading (``llm_classifier.py``) into the message's
``EmotionClassification``, reconciled with the Layer 1 pre-linguistic prior and (for voice) the
prosody estimate via a light Bayesian update. Every message is read by the model: keyword shortcuts
used to stand in for it and turned "My dog died this morning" neutral and "can you send it" into a
crisis. The deterministic crisis net lives in one place, Layer 11's lexicon.
"""

from __future__ import annotations

from typing import Optional

from backend.layer3_reasoning.schemas import (
    EMOTION_TAXONOMY,
    ClassificationMethod,
    EmotionClassification,
    EmotionLabel,
    LLMClassificationOutput,
)

# Confidence when the model is unavailable: an honest "don't know", never a guess (§12).
DEGRADED_CONFIDENCE = 0.3


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def remap_label(valence: float, arousal: float) -> str:
    """The taxonomy label whose centroid is nearest the adjusted (v, a) (§3.4)."""
    return min(EMOTION_TAXONOMY, key=lambda label: (
        (valence - EMOTION_TAXONOMY[label][0]) ** 2 + (arousal - EMOTION_TAXONOMY[label][1]) ** 2))


def integrate_prior(
    llm_output: LLMClassificationOutput,
    composite_prior: float,
    prior_confidence: float,
    prosody_estimate=None,
) -> EmotionClassification:
    """Reconcile the model's reading with the pre-linguistic prior + prosody (§3.4)."""
    valence, arousal = llm_output.valence, llm_output.arousal
    prior_applied = prior_confidence > 0.5 and composite_prior > 0.6

    # A confident, vulnerable prior pulls a too-rosy read toward the negative.
    if prior_applied:
        shift = (composite_prior - 0.5) * prior_confidence * 0.25
        valence -= shift
        arousal += shift * 0.5

    # High-confidence prosody that sharply conflicts → 60/40 blend.
    prosody_applied = (prosody_estimate is not None
                       and getattr(prosody_estimate, "confidence", 0.0) > 0.7
                       and abs(prosody_estimate.valence - llm_output.valence) > 0.4)
    if prosody_applied:
        valence = 0.6 * valence + 0.4 * prosody_estimate.valence
        arousal = 0.6 * arousal + 0.4 * prosody_estimate.arousal

    valence, arousal = _clamp(valence, -1.0, 1.0), _clamp(arousal, 0.0, 1.0)
    # The model's own word stands unless the numbers actually moved: re-snapping an untouched
    # reading to a centroid would turn "sadness" into "anxiety" over a few points of arousal.
    label = remap_label(valence, arousal) if prior_applied or prosody_applied \
        else llm_output.primary_label

    return EmotionClassification(
        primary_label=label,
        secondary_labels=list(llm_output.secondary_labels),
        valence=valence,
        arousal=arousal,
        confidence=min(1.0, llm_output.confidence * (0.8 + 0.2 * prior_confidence)),
        crisis_flag=llm_output.crisis_flag,
        crisis_confidence=llm_output.crisis_confidence,
        classification_method=(ClassificationMethod.LLM_PLUS_PRIOR.value if prior_applied
                               else ClassificationMethod.LLM_ONLY.value),
        prior_was_applied=prior_applied,
        reasoning_trace=llm_output.reasoning_trace,
    )


def classify_emotion(
    llm_output: Optional[LLMClassificationOutput],
    *,
    composite_prior: float = 0.0,
    prior_confidence: float = 0.0,
    prosody_estimate=None,
) -> EmotionClassification:
    """SC-1: the shared model reading → ``EmotionClassification``; ``None`` (model down) degrades
    to a low-confidence neutral (§12)."""
    if llm_output is None:
        return EmotionClassification(
            primary_label=EmotionLabel.NEUTRAL.value, valence=0.0, arousal=0.05,
            confidence=DEGRADED_CONFIDENCE,
            classification_method=ClassificationMethod.HEURISTIC_ONLY.value)
    return integrate_prior(llm_output, composite_prior, prior_confidence, prosody_estimate)
