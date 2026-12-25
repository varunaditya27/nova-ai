"""SC-3 — Intent Classifier (architecture doc §5).

The shared SC-1/SC-3 model reading decides; a small regex table answers only when the model is
unavailable (as a first resort it read "why does nobody like me?" as a request for information).
Two things are computed on every path because they are *hard* constraints (§5.4): an explicit "don't
give me advice" always wins, and an explicit "tell me what to do" is never refused.
"""

from __future__ import annotations

import re
from typing import Optional

from backend.layer3_reasoning.schemas import (
    ClassificationMethod,
    IntentClassification,
    IntentLabel,
    LLMClassificationOutput,
)

# (pattern, label_or_None, confidence). A None label means "matched but not decidable by
# rule alone — defer to the LLM" (architecture doc §5.3).
INTENT_RULES: list[tuple[str, Optional[str], float]] = [
    (r"(just need to vent|just want to vent|not looking for advice|just want to talk)",
     IntentLabel.VENTING.value, 0.95),
    (r"^(what|where|when|who|how|why|which)\s.+\?$",
     IntentLabel.SEEKING_INFORMATION.value, 0.85),
    (r"^(can|could) you\s(help|tell|show|suggest|recommend)",
     IntentLabel.SEEKING_ADVICE.value, 0.80),
    (r"(wanted to let you know|turns out|by the way|btw|^update\b)",
     IntentLabel.PROVIDING_UPDATE.value, 0.75),
    (r"(i don.t know|i'm confused|im confused|what do i do|i can.t decide)",
     None, 0.0),  # ambiguous; LLM required
]

# Intents that imply advice/validation needs on the rule path.
_ADVICE_INTENTS = {
    IntentLabel.SEEKING_ADVICE.value, IntentLabel.PROBLEM_SOLVING.value,
    IntentLabel.DECISION_SUPPORT.value, IntentLabel.GOAL_SETTING.value,
}
_VALIDATION_INTENTS = {
    IntentLabel.SEEKING_VALIDATION.value, IntentLabel.SEEKING_COMFORT.value,
    IntentLabel.VENTING.value,
}

# Phrases that explicitly decline advice (architecture doc §5.4).
NO_ADVICE_PHRASES = [
    "don't give me advice", "dont give me advice", "no advice",
    "not looking for solutions", "not looking for advice",
    "just need to vent", "just want to vent", "just want to talk",
]

RULE_CONFIDENCE_FLOOR = 0.70
LONG_VALIDATION_WORDS = 150
ADVICE_FRUSTRATION_THRESHOLD = 2


def rule_classify(message: str) -> Optional[tuple[str, float]]:
    """Return (label, confidence) for a confident rule match, else ``None`` (§5.3)."""
    lowered = message.lower()
    for pattern, label, confidence in INTENT_RULES:
        if re.search(pattern, lowered):
            if label is not None and confidence > RULE_CONFIDENCE_FLOOR:
                return label, confidence
            return None  # matched an explicitly-ambiguous rule → defer to LLM
    return None


def compute_prefers_no_advice(
    message: str,
    primary_intent: str,
    advice_frustration_count: int = 0,
) -> bool:
    """Hard constraint: should Nova withhold solutions entirely? (architecture doc §5.4)."""
    lowered = message.lower()

    if any(p in lowered for p in NO_ADVICE_PHRASES):
        return True
    if primary_intent == IntentLabel.VENTING.value and "?" not in message:
        return True
    if (primary_intent == IntentLabel.SEEKING_VALIDATION.value
            and len(message.split()) > LONG_VALIDATION_WORDS):
        return True
    if advice_frustration_count > ADVICE_FRUSTRATION_THRESHOLD:
        return True
    return False


# An explicit request for direction. Overrides any "just listen" posture inferred from emotion.
_ASKS_FOR_ADVICE = re.compile(
    r"(what (should|do|can|would) (i|you|u) (do|say|suggest|recommend|think)|should i\b|"
    r"tell me what to do|any (advice|suggestions?|ideas|tips)|how (do|should|can) i\b|"
    r"help me (decide|choose|figure|with)|what would you do|(give|need) (me )?(some )?advice|"
    r"kya kar(u|oon|na chahiye))", re.IGNORECASE)


def asks_for_advice(message: str) -> bool:
    return _ASKS_FOR_ADVICE.search(message or "") is not None


def classify_intent(
    message: str,
    llm_output: Optional[LLMClassificationOutput] = None,
    *,
    advice_frustration_count: int = 0,
) -> IntentClassification:
    """SC-3: the shared model reading → intent, or the regex table when it is ``None`` (§5, §12)."""
    if llm_output is not None:
        intent = IntentClassification(
            primary_intent=llm_output.primary_intent,
            secondary_intent=llm_output.secondary_intent,
            intent_confidence=llm_output.intent_confidence,
            needs_advice=llm_output.needs_advice or llm_output.primary_intent in _ADVICE_INTENTS,
            needs_validation=(llm_output.needs_validation
                              or llm_output.primary_intent in _VALIDATION_INTENTS),
            topic_domain=llm_output.topic_domain,
            classification_method=ClassificationMethod.LLM_ONLY.value)
    else:
        label, confidence = rule_classify(message) or (IntentLabel.CASUAL_CHAT.value, 0.4)
        intent = IntentClassification(
            primary_intent=label, intent_confidence=confidence,
            needs_advice=label in _ADVICE_INTENTS, needs_validation=label in _VALIDATION_INTENTS,
            classification_method=ClassificationMethod.HEURISTIC_ONLY.value)

    intent.prefers_no_advice = compute_prefers_no_advice(
        message, intent.primary_intent, advice_frustration_count)
    if asks_for_advice(message) and not any(p in message.lower() for p in NO_ADVICE_PHRASES):
        intent.needs_advice, intent.prefers_no_advice = True, False
    if intent.prefers_no_advice:
        intent.needs_advice = False
    return intent
