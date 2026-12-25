"""The people in their life, built only from what the user has said about them."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional
from uuid import uuid4


class RelationshipType(str, Enum):
    """Every kind can be chosen on the person's page; most are also understood from how someone is named."""

    FAMILY_IMMEDIATE = "family_immediate"
    FAMILY_EXTENDED = "family_extended"
    ROMANTIC_PARTNER = "romantic_partner"
    CLOSE_FRIEND = "close_friend"
    FRIEND = "friend"
    ACQUAINTANCE = "acquaintance"
    COLLEAGUE = "colleague"
    MANAGER = "manager"
    MENTOR = "mentor"
    PEER_ACADEMIC = "peer_academic"
    PEER_PROFESSIONAL = "peer_professional"
    AUTHORITY_FIGURE = "authority_figure"
    RIVAL = "rival"
    EX = "ex"
    ONLINE_FRIEND = "online_friend"
    UNKNOWN = "unknown"


class SocialEventType(str, Enum):
    CONFLICT_ONSET = "conflict_onset"
    CONFLICT_RESOLUTION = "conflict_resolution"
    RECONNECTION = "reconnection"
    SUPPORT_RECEIVED = "support_received"
    SUPPORT_WITHHELD = "support_withheld"
    BOUNDARY_VIOLATION = "boundary_violation"
    USER_SET_BOUNDARY = "user_set_boundary"
    USER_AVOIDED_CONFLICT = "user_avoided_conflict"


class SocialPatternType(str, Enum):
    RECURRING_CONFLICT_TOPIC = "recurring_conflict_topic"
    RECURRING_SUPPORT_FAILURE = "recurring_support_failure"
    RECURRING_POSITIVE_REINFORCEMENT = "recurring_positive_reinforcement"
    CONFLICT_AVOIDANCE_PATTERN = "conflict_avoidance_pattern"
    SOCIAL_WITHDRAWAL_PATTERN = "social_withdrawal_pattern"
    GONE_QUIET = "gone_quiet"


@dataclass
class PersonNote:
    text: str = ""
    message_id: str = ""


@dataclass
class SocialNode:
    person_id: str = field(default_factory=lambda: str(uuid4()))
    display_name: str = ""
    name_aliases: list[str] = field(default_factory=list)
    relationship_type: str = RelationshipType.UNKNOWN.value
    relationship_subtype: Optional[str] = None              # the word they used: "sister", "lab partner"
    notes: list[PersonNote] = field(default_factory=list)   # what the user has said about them
    relationship_valence: float = 0.0       # how they feel when they talk about them, -1 to 1
    valence_trend: float = 0.0              # above zero: getting better
    first_mentioned: Optional[datetime] = None
    last_mentioned: Optional[datetime] = None
    mention_count: int = 0
    mentions: list[datetime] = field(default_factory=list)  # the latest ones, oldest first
    source_message_ids: list[str] = field(default_factory=list)


@dataclass
class SocialGraph:
    user_id: str = ""
    nodes: dict[str, SocialNode] = field(default_factory=dict)      # by person_id


@dataclass
class SocialEvent:
    """Something that happened between the user and one person."""

    event_id: str = field(default_factory=lambda: str(uuid4()))
    person_id: str = ""
    source_message_id: str = ""
    event_type: str = SocialEventType.CONFLICT_ONSET.value
    summary: str = ""
    event_valence: float = 0.0
    emotional_intensity: float = 0.0        # how strongly they felt when they told Nova
    reported_timestamp: Optional[datetime] = None
    is_resolved: bool = False
    asked_about: bool = False               # Nova has asked how it is now


@dataclass
class SocialPattern:
    pattern_id: str = field(default_factory=lambda: str(uuid4()))
    pattern_type: str = SocialPatternType.RECURRING_CONFLICT_TOPIC.value
    person_ids_involved: list[str] = field(default_factory=list)
    plain_language_description: str = ""
    pattern_confidence: float = 0.0
    last_observed: Optional[datetime] = None
    surfaced_at: Optional[datetime] = None  # when Nova last said it out loud
    is_active: bool = True
