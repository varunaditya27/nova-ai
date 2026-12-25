"""SC-5 — Empathy Hypothesis (architecture doc §7): what the user needs from this reply, and the stance to take.

Said outright instead of left to the writing model, which is what makes it testable. Deterministic, from the outputs of
SC-1 to SC-4. What is known to help this person ("don't give me pep talks") is in their own words in the reply brief."""

from __future__ import annotations

from backend.layer3_reasoning.schemas import (
    BackgroundEmotionalState,
    BESLabel,
    EmotionClassification,
    EmotionLabel,
    EmpathyHypothesis,
    IntentClassification,
    IntentLabel,
    MismatchResult,
    PrimaryNeed,
    ResponsePosture,
)

# Intent → default need (architecture doc §7.3 step 1).
_INTENT_NEED = {
    IntentLabel.VENTING.value: PrimaryNeed.TO_BE_HEARD.value,
    IntentLabel.SEEKING_VALIDATION.value: PrimaryNeed.TO_BE_VALIDATED.value,
    IntentLabel.SEEKING_COMFORT.value: PrimaryNeed.TO_BE_HEARD.value,
    IntentLabel.SHARING_GOOD_NEWS.value: PrimaryNeed.TO_CELEBRATE.value,
    IntentLabel.CASUAL_CHAT.value: PrimaryNeed.DISTRACTION.value,
    IntentLabel.CHECK_IN.value: PrimaryNeed.TO_BE_HEARD.value,
    IntentLabel.SEEKING_ADVICE.value: PrimaryNeed.TO_PROBLEM_SOLVE.value,
    IntentLabel.SEEKING_INFORMATION.value: PrimaryNeed.INFORMATION.value,
    IntentLabel.THINKING_ALOUD.value: PrimaryNeed.TO_THINK_ALOUD.value,
    IntentLabel.PROBLEM_SOLVING.value: PrimaryNeed.TO_PROBLEM_SOLVE.value,
    IntentLabel.GOAL_SETTING.value: PrimaryNeed.TO_PROBLEM_SOLVE.value,
    IntentLabel.DECISION_SUPPORT.value: PrimaryNeed.TO_DECIDE.value,
    IntentLabel.PROVIDING_UPDATE.value: PrimaryNeed.TO_BE_HEARD.value,
    IntentLabel.EXPRESSING_GRATITUDE.value: PrimaryNeed.TO_BE_HEARD.value,
    IntentLabel.EXPRESSING_COMPLAINT.value: PrimaryNeed.TO_BE_HEARD.value,
    IntentLabel.TESTING_NOVA.value: PrimaryNeed.INFORMATION.value,
    IntentLabel.REQUESTING_REFLECTION.value: PrimaryNeed.TO_THINK_ALOUD.value,
}

# Low-arousal negative emotions where the user is processing — give space, don't fill it.
_SIT_WITH_IT_EMOTIONS = {
    EmotionLabel.SADNESS.value, EmotionLabel.NUMBNESS.value, EmotionLabel.DESPAIR.value,
}

# Need → (default posture, BES-negative-drift override posture) (architecture doc §7.4).
_NEED_POSTURE = {
    PrimaryNeed.TO_BE_HEARD.value: (ResponsePosture.VALIDATE_THEN_HOLD.value,
                                    ResponsePosture.VALIDATE_THEN_HOLD.value),
    PrimaryNeed.TO_BE_VALIDATED.value: (ResponsePosture.VALIDATE_THEN_HOLD.value,
                                        ResponsePosture.VALIDATE_THEN_HOLD.value),
    PrimaryNeed.TO_CELEBRATE.value: (ResponsePosture.CELEBRATE.value,
                                     ResponsePosture.CELEBRATE.value),
    PrimaryNeed.TO_PROBLEM_SOLVE.value: (ResponsePosture.VALIDATE_THEN_SOLVE.value,
                                         ResponsePosture.VALIDATE_THEN_SOLVE.value),
    PrimaryNeed.TO_THINK_ALOUD.value: (ResponsePosture.CO_THINK.value,
                                       ResponsePosture.CO_THINK.value),
    PrimaryNeed.TO_DECIDE.value: (ResponsePosture.CO_THINK.value,
                                  ResponsePosture.VALIDATE_THEN_SOLVE.value),
    PrimaryNeed.SPACE_TO_SIT_WITH_IT.value: (ResponsePosture.LISTEN_ONLY.value,
                                             ResponsePosture.LISTEN_ONLY.value),
    PrimaryNeed.INFORMATION.value: (ResponsePosture.INFORM_WITH_WARMTH.value,
                                    ResponsePosture.INFORM_WITH_WARMTH.value),
    PrimaryNeed.DISTRACTION.value: (ResponsePosture.INFORM_WITH_WARMTH.value,
                                    ResponsePosture.GENTLE_REDIRECT.value),
    PrimaryNeed.CRISIS_SUPPORT.value: (ResponsePosture.CRISIS_PROTOCOL.value,
                                       ResponsePosture.CRISIS_PROTOCOL.value),
}

_NEGATIVE_DRIFT = {
    BESLabel.MILD_NEGATIVE_DRIFT.value,
    BESLabel.SIGNIFICANT_NEGATIVE_DRIFT.value,
    BESLabel.DETERIORATING.value,
}

_ADVICE_WITHHELD_NEEDS = {
    PrimaryNeed.TO_BE_HEARD.value,
    PrimaryNeed.TO_BE_VALIDATED.value,
    PrimaryNeed.SPACE_TO_SIT_WITH_IT.value,
}


def map_intent_emotion_to_need(primary_intent: str, primary_emotion: EmotionClassification) -> str:
    """Resolve the user's primary need from intent + emotion (architecture doc §7.3)."""
    need = _INTENT_NEED.get(primary_intent, PrimaryNeed.INFORMATION.value)
    # A user venting in low-arousal grief needs space more than active acknowledgment.
    if (need == PrimaryNeed.TO_BE_HEARD.value
            and primary_emotion.primary_label in _SIT_WITH_IT_EMOTIONS
            and primary_emotion.arousal < 0.3):
        need = PrimaryNeed.SPACE_TO_SIT_WITH_IT.value
    return need


def map_need_to_posture(need: str, bes_label: str) -> str:
    """Map need → posture, applying the BES negative-drift override (architecture doc §7.4)."""
    default_posture, drift_posture = _NEED_POSTURE.get(
        need, (ResponsePosture.INFORM_WITH_WARMTH.value, ResponsePosture.INFORM_WITH_WARMTH.value))
    return drift_posture if bes_label in _NEGATIVE_DRIFT else default_posture


def generate_empathy_hypothesis(
    primary_emotion: EmotionClassification,
    background_state: BackgroundEmotionalState,
    intent: IntentClassification,
    mismatch: MismatchResult,
) -> EmpathyHypothesis:
    """What they need, and the stance that meets it (architecture doc §7.3)."""
    need = map_intent_emotion_to_need(intent.primary_intent, primary_emotion)
    if mismatch.mismatch_detected and mismatch.mismatch_confidence > 0.6:
        need = PrimaryNeed.TO_BE_HEARD.value          # words and signals disagree: lead with presence
    # Asked outright what to do: withholding help would be its own kind of not listening.
    if intent.needs_advice and need in _ADVICE_WITHHELD_NEEDS:
        need = PrimaryNeed.TO_PROBLEM_SOLVE.value
    if primary_emotion.crisis_flag:
        need = PrimaryNeed.CRISIS_SUPPORT.value
    return EmpathyHypothesis(need, map_need_to_posture(need, background_state.bes_label))
