"""The kind of moment this is: one label, from the readings, by fixed rules. Order matters; earlier ones win."""

from __future__ import annotations

from backend.layer3_reasoning.schemas import (
    BackgroundEmotionalState,
    BESLabel,
    ConversationMode,
    EmotionClassification,
    EmotionLabel,
    IntentClassification,
    IntentLabel,
    TopicDomain,
)
from backend.layer3_reasoning.stated_vs_felt import Gap

CRISIS_THRESHOLD = 0.65

_CELEBRATORY = {EmotionLabel.JOY.value, EmotionLabel.PRIDE.value, EmotionLabel.RELIEF.value}
_NEGATIVE_BES = {BESLabel.SIGNIFICANT_NEGATIVE_DRIFT.value, BESLabel.DETERIORATING.value}


def resolve_conversation_mode(
    primary_emotion: EmotionClassification,
    background_state: BackgroundEmotionalState,
    intent: IntentClassification,
    gap: Gap,
) -> str:
    # Crisis always wins; no override possible.
    if primary_emotion.crisis_flag and primary_emotion.crisis_confidence > CRISIS_THRESHOLD:
        return ConversationMode.CRISIS.value

    # A bad time → emotional support, whatever its energy: grief, exhaustion and despair are quiet,
    # so arousal must not gate this. Someone asking how to handle a person gets coaching instead.
    if primary_emotion.valence < -0.4:
        if intent.needs_advice and intent.topic_domain == TopicDomain.RELATIONSHIPS.value:
            return ConversationMode.SOCIAL_COACHING.value
        return ConversationMode.EMOTIONAL_SUPPORT.value

    # Says they are fine in a bad stretch → support, whatever the words say.
    if gap.found and background_state.bes_label in _NEGATIVE_BES:
        return ConversationMode.EMOTIONAL_SUPPORT.value

    # Celebration.
    if (primary_emotion.primary_label in _CELEBRATORY and primary_emotion.valence > 0.3
            and intent.primary_intent == IntentLabel.SHARING_GOOD_NEWS.value):
        return ConversationMode.CELEBRATION.value

    # Technical / informational.
    studied = (TopicDomain.ACADEMICS.value, TopicDomain.CAREER.value, TopicDomain.TECHNOLOGY.value)
    asks_how_it_is = intent.topic_domain == TopicDomain.OTHER.value and intent.needs_advice     # any subject can be studied
    if ((intent.topic_domain in studied or asks_how_it_is)
            and intent.primary_intent in (IntentLabel.SEEKING_INFORMATION.value,
                                          IntentLabel.PROBLEM_SOLVING.value)
            and primary_emotion.valence > -0.2):
        return ConversationMode.TECHNICAL_DISCUSSION.value

    # Goal planning.
    if intent.primary_intent in (IntentLabel.GOAL_SETTING.value,
                                 IntentLabel.DECISION_SUPPORT.value):
        return ConversationMode.GOAL_PLANNING.value

    # Social coaching: they asked what to do about a person. A low mood alone does not ask: "do you love me?" got
    # told to go for a walk.
    if (intent.topic_domain == TopicDomain.RELATIONSHIPS.value and not intent.prefers_no_advice
            and (intent.needs_advice or intent.primary_intent == IntentLabel.SEEKING_ADVICE.value)):
        return ConversationMode.SOCIAL_COACHING.value
    # Left out, or snubbed: hurt by someone, and not asking what to do about it.
    if intent.topic_domain == TopicDomain.RELATIONSHIPS.value and primary_emotion.valence < -0.2:
        return ConversationMode.EMOTIONAL_SUPPORT.value

    # Life review: they asked to look back.
    if intent.primary_intent == IntentLabel.REQUESTING_REFLECTION.value:
        return ConversationMode.LIFE_REVIEW.value

    return ConversationMode.CASUAL.value
