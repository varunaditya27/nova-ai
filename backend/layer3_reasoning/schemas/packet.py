"""SC-6 + the EmotionIntentPacket contract (architecture doc §8, §9)."""

from __future__ import annotations

from dataclasses import dataclass, field

from backend.layer2_memory.schemas import ConversationMode, EmotionVector

from .background_state import BackgroundEmotionalState
from .emotion import EmotionClassification
from .empathy import EmpathyHypothesis
from .intent import IntentClassification, TopicDomain
from .mismatch import MismatchResult


@dataclass
class EmotionIntentPacket:
    """The read-only contract Layer 3 hands to all downstream layers (architecture doc §9).

    Computed once per message, never modified after emission. Numeric scores are
    consumed only by orchestration logic; the writing model sees only ``response_instruction``.
    """

    # Primary emotion.
    primary_emotion: EmotionClassification = field(default_factory=EmotionClassification)

    # Background emotional state.
    background_state: BackgroundEmotionalState = field(default_factory=BackgroundEmotionalState)

    # Intent.
    intent: IntentClassification = field(default_factory=IntentClassification)
    topic_domain: str = TopicDomain.OTHER.value
    prefers_no_advice: bool = False

    # Mismatch.
    mismatch: MismatchResult = field(default_factory=MismatchResult)

    # Empathy hypothesis.
    empathy_hypothesis: EmpathyHypothesis = field(default_factory=EmpathyHypothesis)

    # Conversation mode (single governing label).
    conversation_mode: str = ConversationMode.CASUAL.value

    # Safety flags.
    crisis_active: bool = False
    crisis_confidence: float = 0.0

    # For the writing model: plain language, no scores.
    response_instruction: str = "Respond naturally and warmly."

    classifier_ok: bool = False          # the model actually read this message

    @property
    def emotion_vector(self) -> EmotionVector:
        """Convenience: the primary emotion's (valence, arousal) (architecture doc §9)."""
        return self.primary_emotion.emotion_vector
