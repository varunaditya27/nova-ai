"""Layer 3 — Emotion, Intent and Reasoning: what this message means, from this person, today.

``llm_classifier`` reads it with the model, once. ``emotion_classifier`` and ``intent_classifier`` turn that reading
into a feeling and an intent, ``background_state`` says how the last two weeks have been, ``stated_vs_felt`` notices
"I'm fine" when nothing else says so, ``posture`` picks the stance of the reply, ``mode_resolver`` names the kind of
moment, and ``packet_builder`` runs them in that order."""

from backend.layer3_reasoning.packet_builder import build_emotion_intent_packet
from backend.layer3_reasoning.schemas import (
    BackgroundEmotionalState,
    BESLabel,
    ConversationMode,
    EmotionClassification,
    EmotionIntentPacket,
    IntentClassification,
)

__all__ = ["BESLabel", "BackgroundEmotionalState", "ConversationMode", "EmotionClassification", "EmotionIntentPacket",
           "IntentClassification", "build_emotion_intent_packet"]
