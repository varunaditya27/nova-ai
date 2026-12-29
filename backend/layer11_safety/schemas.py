"""Schemas for Layer 11: what a warning sign is, and the record of having acted on one."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional


class CrisisTier(str, Enum):
    NONE = "none"
    TIER_3 = "tier_3"   # heavier than the rest of it: the normal reply, paying closer attention
    TIER_2 = "tier_2"   # thinking of dying, or being hurt: the reply is replaced by care and helplines
    TIER_1 = "tier_1"   # about to act


class CrisisKind(str, Enum):
    SELF = "self"                         # they may hurt themselves
    HURT_BY_OTHERS = "hurt_by_others"     # someone is hurting them
    HURTING_OTHERS = "hurting_others"     # they may hurt someone
    FOR_SOMEONE_ELSE = "for_someone_else"  # they are frightened for somebody


@dataclass
class CrisisSignal:
    tier: str = CrisisTier.NONE.value
    kind: str = CrisisKind.SELF.value
    needs_confirmation: bool = False      # ambiguous wording: ask Layer 3's reading before acting
    worded: bool = True                   # something in the words themselves; False when only the model read it there
    user_id: Optional[str] = None
    detected_at: Optional[datetime] = None

    @property
    def is_crisis(self) -> bool:
        """Tiers 1 and 2 replace the normal reply; Tier 3 only sharpens attention."""
        return self.tier in (CrisisTier.TIER_1.value, CrisisTier.TIER_2.value)


@dataclass
class SafetyRecordEntry:
    entry_type: str
    detail: str = ""
    tier: Optional[str] = None
    session_id: Optional[str] = None
    content_hash: str = ""
    previous_entry_hash: str = ""
    chain_hash: str = ""
    entry_id: str = field(default_factory=lambda: uuid.uuid4().hex)
    timestamp: Optional[datetime] = None
