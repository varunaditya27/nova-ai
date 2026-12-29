"""What Layer 2 keeps. Everything taken from a message names it, so that forgetting can reach it."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Optional
from uuid import UUID, uuid4


@dataclass
class EmotionVector:
    valence: float = 0.0       # -1 awful, 1 wonderful
    arousal: float = 0.0       # 0 still, 1 intense
    dominant_label: str = "neutral"


# ── Moments ──────────────────────────────────────────────────────────────────
@dataclass
class EpisodicMemory:
    """Something that happened, as Nova noted it."""

    memory_id: UUID = field(default_factory=uuid4)
    user_id: Optional[UUID] = None
    session_id: Optional[UUID] = None
    summary: str = ""
    embedding: list[float] = field(default_factory=list)
    topic_tags: list[str] = field(default_factory=list)
    created_at: Optional[datetime] = None
    emotion_vector: EmotionVector = field(default_factory=EmotionVector)     # how they were when they told her

    importance_score: float = 0.0
    S_current: float = 0.0                         # strength: fades with time, grows when it proves useful
    decay_rate: float = 0.0
    last_decay_computed_at: Optional[datetime] = None
    is_archived: bool = False                      # faded: comes second to a fresher one
    is_deleted: bool = False

    is_anchored: bool = False                      # the user asked Nova to keep it; never fades
    is_user_confirmed: bool = False                # they checked or worded it; never folded into a generalisation
    auto_expiry_date: Optional[date] = None        # the day they asked for it to be forgotten
    source_message_ids: list[str] = field(default_factory=list)
    answers: str = ""                              # id of the open thread this settles (Layer 1)


@dataclass
class EpisodicCluster:
    """Moments alike enough to be one thing Nova simply knows."""

    members: list[EpisodicMemory] = field(default_factory=list)


@dataclass
class ScoredMemory:
    memory: EpisodicMemory
    similarity: float = 0.0              # to the message
    score: float = 0.0
    fuzzy_temporal_label: str = ""       # "three weeks ago"


# ── Facts ────────────────────────────────────────────────────────────────────
@dataclass
class EarlierFact:
    """What used to be so, and until when."""

    statement: str
    until: datetime
    source_message_ids: list[str] = field(default_factory=list)


@dataclass
class SemanticMemory:
    """Something Nova simply knows about them."""

    memory_id: UUID = field(default_factory=uuid4)
    user_id: Optional[UUID] = None
    statement: str = ""
    embedding: list[float] = field(default_factory=list)
    confidence: float = 0.5
    evidence_count: int = 0                        # times it has come up
    created_at: Optional[datetime] = None
    last_confirmed_at: Optional[datetime] = None
    earlier: list[EarlierFact] = field(default_factory=list)
    is_deprecated: bool = False
    ended_at: Optional[datetime] = None            # it was so until then; None when it was only a duplicate
    source_message_ids: list[str] = field(default_factory=list)


# ── What is going on, and what helps ─────────────────────────────────────────
@dataclass
class UserProfile:
    preferred_name: Optional[str] = None


@dataclass
class LifeSituation:
    situation_id: UUID = field(default_factory=uuid4)
    description: str = ""
    started_at: Optional[datetime] = None
    emotional_weight: float = 0.0                  # above zero: it weighs on them
    status: str = "active"                         # active | ended
    last_mentioned_at: Optional[datetime] = None
    ended_at: Optional[datetime] = None
    source_message_ids: list[str] = field(default_factory=list)


@dataclass
class Stressor:
    """A stressful situation as Layer 3 weighs it: what is new weighs most."""

    intensity: float = 0.0
    duration_days: int = 0


@dataclass
class LifeContext:
    active_situations: list[LifeSituation] = field(default_factory=list)     # the ended ones stay, with their dates


@dataclass
class TriggerPattern:
    trigger_id: UUID = field(default_factory=uuid4)
    description: str = ""
    evidence_count: int = 0
    source_message_ids: list[str] = field(default_factory=list)


@dataclass
class PsychologicalModel:
    """What they have said helps or upsets them. Never inferred."""

    preferred_support_style: Optional[str] = None
    support_source_message_ids: list[str] = field(default_factory=list)
    known_triggers: list[TriggerPattern] = field(default_factory=list)


@dataclass
class UserWorldModel:
    user_id: UUID
    created_at: Optional[datetime] = None
    profile: UserProfile = field(default_factory=UserProfile)
    life_context: LifeContext = field(default_factory=LifeContext)
    psychological_model: PsychologicalModel = field(default_factory=PsychologicalModel)


# ── Nova herself ─────────────────────────────────────────────────────────────
@dataclass
class BeliefUpdateEvent:
    updated_at: datetime
    prior_statement: str


@dataclass
class IdentityMemory:
    belief_id: UUID = field(default_factory=uuid4)
    statement: str = ""
    centrality: float = 0.5                        # how much of her it is; the more, the harder to change
    doubts: list[float] = field(default_factory=list)      # how strong each reason against it was, until they add up
    update_history: list[BeliefUpdateEvent] = field(default_factory=list)
    is_immutable: bool = False


@dataclass
class IdentityContradiction:
    belief_id: UUID
    evidence_summary: str
    strength: float
