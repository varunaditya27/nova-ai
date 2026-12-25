"""Layer 3 §9.1 — the structured reading, as plain-language instructions for the writing model."""

from __future__ import annotations

from backend.layer3_reasoning.schemas import (
    EmpathyHypothesis,
    MismatchPosture,
    MismatchResult,
    ResponsePosture,
)

# What to do with this one message. Concrete, because "acknowledge their feelings" gets a 7B model to say "that must be
# tough", which is what people say when they are not listening.
_POSTURE_INSTRUCTIONS: dict[str, str] = {
    ResponsePosture.VALIDATE_THEN_HOLD.value:
        "This is hard on them. Agree that it is, in your own words, using a detail from their message. "
        "Then stop, or ask one small question about that detail.",
    ResponsePosture.VALIDATE_THEN_SOLVE.value:
        "A few words about what is bothering them, using a detail from their message, "
        "then real help: what you would do first, and why.",
    ResponsePosture.CELEBRATE.value:
        "This is good news. Be glad with them, in their energy, about the exact thing they did.",
    ResponsePosture.CO_THINK.value:
        "Think it through with them. Say how it looks to you and what you would want to know; the choice is theirs.",
    ResponsePosture.INFORM_WITH_WARMTH.value: "Answer what they asked, correctly and plainly.",
    ResponsePosture.GENTLE_REDIRECT.value:
        "They would like to think about something else for a while. Go along with it.",
    ResponsePosture.LISTEN_ONLY.value:
        "Say very little: one true sentence about what they told you, and room for more. No advice.",
    ResponsePosture.CRISIS_PROTOCOL.value: "",          # Layer 11 answers; this is never read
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
