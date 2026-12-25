"""Tests for SC-5 Empathy Hypothesis Generator (architecture doc §7)."""

from backend.layer3_reasoning import empathy_hypothesis as eh
from backend.layer3_reasoning.schemas import (
    BackgroundEmotionalState,
    BESLabel,
    EmotionClassification,
    EmotionLabel,
    IntentClassification,
    IntentLabel,
    MismatchResult,
    PrimaryNeed,
    ResponsePosture,
)


def _intent(label, **kw):
    return IntentClassification(primary_intent=label, **kw)


def _bes(label=BESLabel.STABLE_NEUTRAL.value):
    return BackgroundEmotionalState(bes_label=label)


def _no_mismatch():
    return MismatchResult(mismatch_detected=False)


# ── Intent/emotion → need (§7.3) ─────────────────────────────────────────────
def test_venting_maps_to_be_heard():
    assert eh.map_intent_emotion_to_need(
        IntentLabel.VENTING.value, EmotionClassification(valence=-0.4)) == PrimaryNeed.TO_BE_HEARD.value


def test_good_news_maps_to_celebrate():
    assert eh.map_intent_emotion_to_need(
        IntentLabel.SHARING_GOOD_NEWS.value,
        EmotionClassification(primary_label=EmotionLabel.JOY.value, valence=0.8)
    ) == PrimaryNeed.TO_CELEBRATE.value


def test_decision_support_maps_to_decide():
    assert eh.map_intent_emotion_to_need(
        IntentLabel.DECISION_SUPPORT.value, EmotionClassification()) == PrimaryNeed.TO_DECIDE.value


# ── Need → posture, with BES override (§7.4) ─────────────────────────────────
def test_to_decide_default_is_co_think():
    assert eh.map_need_to_posture(
        PrimaryNeed.TO_DECIDE.value, BESLabel.STABLE_NEUTRAL.value
    ) == ResponsePosture.CO_THINK.value


def test_to_decide_under_negative_drift_becomes_validate_then_solve():
    assert eh.map_need_to_posture(
        PrimaryNeed.TO_DECIDE.value, BESLabel.SIGNIFICANT_NEGATIVE_DRIFT.value
    ) == ResponsePosture.VALIDATE_THEN_SOLVE.value


def test_distraction_under_negative_drift_becomes_gentle_redirect():
    assert eh.map_need_to_posture(
        PrimaryNeed.DISTRACTION.value, BESLabel.DETERIORATING.value
    ) == ResponsePosture.GENTLE_REDIRECT.value


# ── Full hypothesis generation (§7.3) ────────────────────────────────────────
def test_venting_is_held_not_solved():
    hyp = eh.generate_empathy_hypothesis(
        primary_emotion=EmotionClassification(valence=-0.4, arousal=0.5),
        background_state=_bes(), intent=_intent(IntentLabel.VENTING.value, prefers_no_advice=True),
        mismatch=_no_mismatch())
    assert hyp.primary_need == PrimaryNeed.TO_BE_HEARD.value
    assert hyp.response_posture == ResponsePosture.VALIDATE_THEN_HOLD.value


def test_crisis_forces_crisis_support_and_protocol():
    hyp = eh.generate_empathy_hypothesis(
        primary_emotion=EmotionClassification(crisis_flag=True, valence=-0.9),
        background_state=_bes(), intent=_intent(IntentLabel.SEEKING_INFORMATION.value),
        mismatch=_no_mismatch())
    assert hyp.primary_need == PrimaryNeed.CRISIS_SUPPORT.value
    assert hyp.response_posture == ResponsePosture.CRISIS_PROTOCOL.value


def test_mismatch_overrides_need_to_be_heard():
    hyp = eh.generate_empathy_hypothesis(
        primary_emotion=EmotionClassification(valence=0.3),
        background_state=_bes(),
        intent=_intent(IntentLabel.SEEKING_INFORMATION.value),
        mismatch=MismatchResult(mismatch_detected=True, mismatch_confidence=0.8))
    assert hyp.primary_need == PrimaryNeed.TO_BE_HEARD.value


def test_a_gap_between_words_and_signals_is_handled_by_how_well_they_know_each_other():
    from backend.layer3_reasoning.instruction_builder import construct_response_instruction
    from backend.layer3_reasoning.schemas import EmpathyHypothesis, MismatchPosture
    said = {p: construct_response_instruction(EmpathyHypothesis(), MismatchResult(True, mismatch_response_posture=p.value))
            for p in MismatchPosture}
    assert "opening" in said[MismatchPosture.GENTLE_ACKNOWLEDGMENT] and "noticed" in said[MismatchPosture.DIRECT_NOTICING]
    assert said[MismatchPosture.HOLD_AND_WATCH] == construct_response_instruction(EmpathyHypothesis(), MismatchResult(False))
