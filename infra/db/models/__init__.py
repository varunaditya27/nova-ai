"""ORM models mapping per-layer relational state. Importing this registers every table on Base.metadata."""
from __future__ import annotations

from infra.db.models.format_profile import FormatProfile
from infra.db.models.goals import Goal
from infra.db.models.jobs import JobRun
from infra.db.models.longitudinal import (
    BehavioralPattern,
    LifeCalendarEntry,
    LifeEventRow,
    LongitudinalSummary,
    Retrospective,
)
from infra.db.models.memory import (
    EpisodicMemory,
    IdentityMemory,
    MemoryAudit,
    SemanticMemory,
    UserWorldModel,
)
from infra.db.models.message import ConversationMessage
from infra.db.models.narrative_thread import NarrativeThreadRow
from infra.db.models.onboarding import OnboardingState
from infra.db.models.privacy import PrivacyAudit
from infra.db.models.proactivity import ProactiveItem
from infra.db.models.relationship import RelationshipState
from infra.db.models.safety import SafetyEvent, SafetyRecordEntry
from infra.db.models.session import Session
from infra.db.models.settings import UserSetting
from infra.db.models.social import SocialEvent, SocialGraph, SocialPattern
from infra.db.models.sync import SyncDelta
from infra.db.models.tool_records import ToolRecordRow
from infra.db.models.tools import ToolAction

__all__ = [
    "Session", "ConversationMessage",
    "EpisodicMemory", "SemanticMemory", "IdentityMemory", "MemoryAudit", "UserWorldModel",
    "RelationshipState", "Goal", "ProactiveItem", "SafetyEvent",
    "PrivacyAudit", "LongitudinalSummary", "ToolAction", "OnboardingState",
    "SyncDelta", "SocialGraph", "SocialEvent", "SocialPattern", "FormatProfile",
    "BehavioralPattern", "LifeCalendarEntry", "Retrospective", "SafetyRecordEntry",
    "NarrativeThreadRow", "LifeEventRow", "JobRun", "ToolRecordRow", "UserSetting",
]
