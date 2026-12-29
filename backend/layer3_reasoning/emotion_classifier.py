"""What they are feeling: the model's reading, weighed against how the message was written (Layer 1).

Every message is read by the model. Keyword shortcuts used to stand in for it and turned "My dog died this
morning" neutral and "can you send it" into a crisis."""

from __future__ import annotations

from typing import Optional

from backend.layer3_reasoning.schemas import EMOTION_TAXONOMY, EmotionClassification, ModelReading

_VULNERABLE = 0.6             # below this, how it was written says nothing worth acting on
_PULL = 1 / 6                 # how far it can pull a too-rosy reading
_UNREAD_AROUSAL = 0.05


def _clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


def nearest_label(valence: float, arousal: float) -> str:
    return min(EMOTION_TAXONOMY, key=lambda label: (
        (valence - EMOTION_TAXONOMY[label][0]) ** 2 + (arousal - EMOTION_TAXONOMY[label][1]) ** 2))


def classify_emotion(reading: Optional[ModelReading], vulnerability: float = 0.0) -> EmotionClassification:
    """``None`` (the model is down) is an honest "don't know": neutral, and ``classifier_ok`` says so."""
    if reading is None:
        return EmotionClassification(arousal=_UNREAD_AROUSAL)
    valence, arousal, label = reading.valence, reading.arousal, reading.primary_label
    if vulnerability > _VULNERABLE:
        pull = (vulnerability - 0.5) * _PULL
        valence, arousal = _clamp(valence - pull, -1.0, 1.0), _clamp(arousal + pull / 2, 0.0, 1.0)
        label = nearest_label(valence, arousal)      # only when the numbers moved: the model's word stands otherwise
    return EmotionClassification(primary_label=label, valence=valence, arousal=arousal,
                                 crisis_flag=reading.crisis_flag, crisis_confidence=reading.crisis_confidence)
