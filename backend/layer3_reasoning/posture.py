"""The stance the reply takes, and how the writing model is told about it.

Decided here instead of left to the writing model, which is what makes it testable. What is known to help this
person ("don't give me pep talks") is in their own words in the reply brief."""

from __future__ import annotations

from backend.layer3_reasoning.schemas import (
    NEGATIVE_DRIFT,
    BackgroundEmotionalState,
    EmotionClassification,
    EmotionLabel,
    IntentClassification,
    IntentLabel,
    Opening,
    ResponsePosture,
)
from backend.layer3_reasoning.stated_vs_felt import Gap

_HOLD, _SOLVE = ResponsePosture.VALIDATE_THEN_HOLD, ResponsePosture.VALIDATE_THEN_SOLVE
_THINK, _INFORM = ResponsePosture.CO_THINK, ResponsePosture.INFORM_WITH_WARMTH
_BY_INTENT = {
    IntentLabel.VENTING.value: _HOLD, IntentLabel.SEEKING_VALIDATION.value: _HOLD,
    IntentLabel.SEEKING_COMFORT.value: _HOLD, IntentLabel.CHECK_IN.value: _HOLD,
    IntentLabel.PROVIDING_UPDATE.value: _HOLD, IntentLabel.EXPRESSING_GRATITUDE.value: _HOLD,
    IntentLabel.EXPRESSING_COMPLAINT.value: _HOLD, IntentLabel.SHARING_GOOD_NEWS.value: ResponsePosture.CELEBRATE,
    IntentLabel.SEEKING_ADVICE.value: _SOLVE, IntentLabel.PROBLEM_SOLVING.value: _SOLVE,
    IntentLabel.GOAL_SETTING.value: _SOLVE, IntentLabel.THINKING_ALOUD.value: _THINK,
    IntentLabel.REQUESTING_REFLECTION.value: _THINK, IntentLabel.DECISION_SUPPORT.value: _THINK,
    IntentLabel.CASUAL_CHAT.value: _INFORM, IntentLabel.SEEKING_INFORMATION.value: _INFORM,
    IntentLabel.TESTING_NOVA.value: _INFORM,
}
# In a bad stretch, a decision needs more than thinking along, and small talk may be a break from it.
_IN_A_BAD_STRETCH = {IntentLabel.DECISION_SUPPORT.value: _SOLVE,
                     IntentLabel.CASUAL_CHAT.value: ResponsePosture.GENTLE_REDIRECT}
_QUIET_FEELINGS = {EmotionLabel.SADNESS.value, EmotionLabel.NUMBNESS.value, EmotionLabel.DESPAIR.value}
_SURE_OF_THE_GAP = 0.6

# Concrete, because "acknowledge their feelings" gets a 7B model to say "that must be tough", which is what people
# say when they are not listening.
_INSTRUCTIONS = {
    _HOLD: "This is hard on them. They know that, so don't tell them. Say what you make of it, as their friend, or ask "
           "one small thing about them. Do not repeat their words back.",
    _SOLVE: "A few words about what is bothering them, using a detail from their message, "
            "then real help: what you would do first, and why.",
    ResponsePosture.CELEBRATE:
        "This is good news. Be loud and happy with them, without praising them: open with a short cheer of your own, "
        'like "YES" or "Finally!", then one thing about it.',
    _THINK: "Think it through with them. Say how it looks to you and what you would want to know; the choice is theirs.",
    _INFORM: "Answer what they asked, correctly and plainly.",
    ResponsePosture.GENTLE_REDIRECT: "They would like to think about something else for a while. Go along with it.",
    ResponsePosture.LISTEN_ONLY:
        "Say very little: one plain sentence with something you know about who or what this is, and room for more. "
        "No advice, no questions.",
}
_OPENINGS = {
    Opening.LEAVE_ROOM.value: " Leave a small opening without probing directly.",
    Opening.SAY_SO.value: " What they say and how they seem don't match. You know them well enough to say, gently, "
                          "that you noticed.",
}


def choose_posture(emotion: EmotionClassification, background: BackgroundEmotionalState, intent: IntentClassification,
                   gap: Gap) -> ResponsePosture:
    label = intent.primary_intent
    posture = _BY_INTENT[label]
    if background.bes_label in NEGATIVE_DRIFT:
        posture = _IN_A_BAD_STRETCH.get(label, posture)
    if posture is _HOLD and emotion.primary_label in _QUIET_FEELINGS and emotion.arousal < 0.3:
        posture = ResponsePosture.LISTEN_ONLY        # grief that has gone quiet needs room, not words
    if gap.found and gap.confidence > _SURE_OF_THE_GAP:
        posture = _HOLD
    if intent.needs_advice and posture in (_HOLD, ResponsePosture.LISTEN_ONLY):
        return _SOLVE                                # asked outright: withholding help is not listening either
    return posture


def instruction(posture: ResponsePosture, gap: Gap) -> str:
    return _INSTRUCTIONS[posture] + _OPENINGS.get(gap.opening, "")
