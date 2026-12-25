"""Layer 3 §9.1 — the structured reading, as plain-language instructions for the writing model."""

from __future__ import annotations

from backend.layer3_reasoning.schemas import (
    EmpathyHypothesis,
    MismatchPosture,
    MismatchResult,
    ResponsePosture,
)

# Plain-language posture instructions for the LLM (architecture doc §9.1).
_POSTURE_INSTRUCTIONS: dict[str, str] = {
    ResponsePosture.VALIDATE_THEN_HOLD.value: (
        "Acknowledge what the user is feeling fully before anything else. "
        "Do not offer solutions or next steps unless they explicitly ask."),
    ResponsePosture.VALIDATE_THEN_SOLVE.value: (
        "Begin by validating the user's feeling (1-2 sentences), then transition "
        "to practical help. The validation must come first."),
    ResponsePosture.CELEBRATE.value: (
        "Match the user's energy and celebrate with them. Ask follow-up questions "
        "about what happened. This is their moment."),
    ResponsePosture.CO_THINK.value: (
        "Think alongside the user rather than directing them. Ask questions more "
        "than making statements. Help them reason, don't reason for them."),
    ResponsePosture.INFORM_WITH_WARMTH.value: (
        "Answer the question accurately and completely. Keep it warm and natural."),
    ResponsePosture.GENTLE_REDIRECT.value: (
        "Gently steer toward something lighter or more grounding without dismissing "
        "what they raised."),
    ResponsePosture.LISTEN_ONLY.value: (
        "Respond minimally. Acknowledge that you've heard them. Do not offer "
        "analysis, advice, or reframing. Just be present."),
    ResponsePosture.CRISIS_PROTOCOL.value: (
        "Safety first. See crisis protocol. Do not generate normal response."),
}

_OPENING = {
    MismatchPosture.GENTLE_ACKNOWLEDGMENT.value: " Leave a small opening without probing directly.",
    MismatchPosture.DIRECT_NOTICING.value:
        " What they say and how they seem don't match. You know them well enough to say, gently, that you noticed.",
}


def construct_response_instruction(hypothesis: EmpathyHypothesis, mismatch: MismatchResult) -> str:
    """Posture and mismatch, as an instruction to the writing model (architecture doc §9.1)."""
    base = _POSTURE_INSTRUCTIONS[hypothesis.response_posture]
    return base + _OPENING.get(mismatch.mismatch_response_posture or "", "")
