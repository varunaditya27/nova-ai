"""Schemas for Layer 2 — Cognition & Memory.

The complete data contract for the Memory Arbiter and every sub-component, per
``docs/layer-2-architecture.md``. Pure-stdlib (`dataclasses` + `enum`); no ORM/pydantic.

Memory types: Episodic, Semantic, Identity, and the User World Model. Processing/state types:
recall scoring, consolidation clusters and the audit trail. Short-term memory is the message log
itself (``infra/db/message_store.py``), so it survives a restart.

Split by sub-component into submodules; this ``__init__`` re-exports everything so
``from backend.layer2_memory.schemas import X`` keeps working unchanged regardless of which
submodule ``X`` actually lives in.
"""

from __future__ import annotations

from .audit import AuditEvent
from .emotion import EmotionVector
from .enums import (
    BASE_IMPORTANCE,
    AuditEventType,
    ConversationMode,
    IdentityCategory,
    ImportanceCategory,
    SemanticMemoryType,
)
from .episodic import EpisodicMemory, RecallEvent
from .fce import EpisodicCluster
from .identity import BeliefUpdateEvent, IdentityContradiction, IdentityEvidence, IdentityMemory
from .recall import Memory, ScoredMemory
from .semantic import SemanticMemory
from .uwm import (
    CommunicationModel,
    LifeContext,
    LifeSituation,
    PersonNode,
    PsychologicalModel,
    RelationshipGraph,
    Stressor,
    TriggerPattern,
    UserProfile,
    UserWorldModel,
    UWMLifeEvent,
)

__all__ = [
    "AuditEvent",
    "AuditEventType",
    "BASE_IMPORTANCE",
    "BeliefUpdateEvent",
    "CommunicationModel",
    "ConversationMode",
    "EmotionVector",
    "EpisodicCluster",
    "EpisodicMemory",
    "IdentityCategory",
    "IdentityContradiction",
    "IdentityEvidence",
    "IdentityMemory",
    "ImportanceCategory",
    "LifeContext",
    "LifeSituation",
    "Memory",
    "PersonNode",
    "PsychologicalModel",
    "RecallEvent",
    "RelationshipGraph",
    "ScoredMemory",
    "SemanticMemory",
    "SemanticMemoryType",
    "Stressor",
    "TriggerPattern",
    "UWMLifeEvent",
    "UserProfile",
    "UserWorldModel",
]
