"""What Layer 3 says about a message. The numbers steer the code; the writing model is only ever given
``response_instruction``. The label sets are also the classifier's answer sheet, so every member is one the
model can return."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum


class ConversationMode(str, Enum):
    """What kind of moment this is. One name, used by every layer."""

    CRISIS = "crisis"
    EMOTIONAL_SUPPORT = "emotional_support"
    CELEBRATION = "celebration"
    TECHNICAL_DISCUSSION = "technical_discussion"
    GOAL_PLANNING = "goal_planning"
    SOCIAL_COACHING = "social_coaching"
    LIFE_REVIEW = "life_review"
    CASUAL = "casual"


class EmotionLabel(str, Enum):
    JOY = "joy"
    CONTENTMENT = "contentment"
    PRIDE = "pride"
    NEUTRAL = "neutral"
    CURIOSITY = "curiosity"
    FRUSTRATION = "frustration"
    ANXIETY = "anxiety"
    SADNESS = "sadness"
    ANGER = "anger"
    SHAME = "shame"
    LONELINESS = "loneliness"
    OVERWHELM = "overwhelm"
    DESPAIR = "despair"
    NUMBNESS = "numbness"
    AMBIVALENCE = "ambivalence"
    RELIEF = "relief"


# Where each feeling sits: (pleasant, intense). A feeling off the list becomes its nearest neighbour.
EMOTION_TAXONOMY: dict[str, tuple[float, float]] = {
    "joy": (0.80, 0.65), "contentment": (0.50, 0.20), "pride": (0.60, 0.50), "neutral": (0.00, 0.15),
    "curiosity": (0.30, 0.50), "frustration": (-0.50, 0.60), "anxiety": (-0.55, 0.75), "sadness": (-0.75, 0.20),
    "anger": (-0.70, 0.80), "shame": (-0.75, 0.35), "loneliness": (-0.60, 0.25), "overwhelm": (-0.60, 0.75),
    "despair": (-0.85, 0.10), "numbness": (-0.25, 0.05), "ambivalence": (0.00, 0.40), "relief": (0.50, 0.25),
}


class IntentLabel(str, Enum):
    VENTING = "venting"
    SEEKING_VALIDATION = "seeking_validation"
    SEEKING_COMFORT = "seeking_comfort"
    SHARING_GOOD_NEWS = "sharing_good_news"
    CASUAL_CHAT = "casual_chat"
    CHECK_IN = "check_in"
    SEEKING_ADVICE = "seeking_advice"
    SEEKING_INFORMATION = "seeking_information"
    THINKING_ALOUD = "thinking_aloud"
    PROBLEM_SOLVING = "problem_solving"
    GOAL_SETTING = "goal_setting"
    DECISION_SUPPORT = "decision_support"
    PROVIDING_UPDATE = "providing_update"
    EXPRESSING_GRATITUDE = "expressing_gratitude"
    EXPRESSING_COMPLAINT = "expressing_complaint"
    TESTING_NOVA = "testing_nova"
    REQUESTING_REFLECTION = "requesting_reflection"


class TopicDomain(str, Enum):
    ACADEMICS = "academics"
    TECHNOLOGY = "technology"
    CAREER = "career"
    RELATIONSHIPS = "relationships"
    HEALTH = "health"
    EXISTENTIAL = "existential"
    SOCIAL = "social"
    OTHER = "other"


class BESLabel(str, Enum):
    """How the last two weeks have been."""

    STABLE_POSITIVE = "stable_positive"
    STABLE_NEUTRAL = "stable_neutral"
    MILD_NEGATIVE_DRIFT = "mild_negative_drift"
    SIGNIFICANT_NEGATIVE_DRIFT = "significant_negative_drift"
    IMPROVING = "improving"
    DETERIORATING = "deteriorating"
    VOLATILE = "volatile"
    INSUFFICIENT_DATA = "insufficient_data"


NEGATIVE_DRIFT = {BESLabel.MILD_NEGATIVE_DRIFT.value, BESLabel.SIGNIFICANT_NEGATIVE_DRIFT.value,
                  BESLabel.DETERIORATING.value}


class ResponsePosture(str, Enum):
    """The stance the reply takes."""

    VALIDATE_THEN_HOLD = "validate_then_hold"
    VALIDATE_THEN_SOLVE = "validate_then_solve"
    CELEBRATE = "celebrate"
    CO_THINK = "co_think"
    INFORM_WITH_WARMTH = "inform_with_warmth"
    GENTLE_REDIRECT = "gentle_redirect"
    LISTEN_ONLY = "listen_only"


class Opening(str, Enum):
    """What to do when they say they are fine and nothing else says so."""

    NONE = "none"
    LEAVE_ROOM = "leave_room"
    SAY_SO = "say_so"


@dataclass
class ModelReading:
    """The one model call's answer, feeling and intent together."""

    primary_label: str = EmotionLabel.NEUTRAL.value
    valence: float = 0.0
    arousal: float = 0.0
    crisis_flag: bool = False
    crisis_confidence: float = 0.0
    primary_intent: str = IntentLabel.CASUAL_CHAT.value
    needs_advice: bool = False
    topic_domain: str = TopicDomain.OTHER.value


@dataclass
class EmotionClassification:
    primary_label: str = EmotionLabel.NEUTRAL.value
    valence: float = 0.0
    arousal: float = 0.0
    crisis_flag: bool = False
    crisis_confidence: float = 0.0

    @property
    def intensity(self) -> float:
        """0 to 1, however pleasant."""
        return min(1.0, (self.valence ** 2 + self.arousal ** 2) ** 0.5 / 2 ** 0.5)


@dataclass
class BackgroundEmotionalState:
    bes_label: str = BESLabel.INSUFFICIENT_DATA.value


@dataclass
class IntentClassification:
    primary_intent: str = IntentLabel.CASUAL_CHAT.value
    needs_advice: bool = False
    prefers_no_advice: bool = False
    topic_domain: str = TopicDomain.OTHER.value


@dataclass
class EmotionIntentPacket:
    """Read once per message, never changed afterwards."""

    primary_emotion: EmotionClassification = field(default_factory=EmotionClassification)
    background_state: BackgroundEmotionalState = field(default_factory=BackgroundEmotionalState)
    intent: IntentClassification = field(default_factory=IntentClassification)
    conversation_mode: str = ConversationMode.CASUAL.value
    crisis_confidence: float = 0.0
    response_instruction: str = "Respond naturally and warmly."
    classifier_ok: bool = False          # the model actually read this message
