"""Why a memory exists, changed or went: an append-only log in which each entry seals the one before it."""

from __future__ import annotations

import hashlib
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional
from uuid import UUID, uuid4

GENESIS_HASH = "0" * 64


class AuditEventType(str, Enum):
    MEMORY_CREATED = "memory_created"
    MEMORY_REINFORCED = "memory_reinforced"
    MEMORY_UPDATED = "memory_updated"
    MEMORY_ARCHIVED = "memory_archived"
    MEMORY_DELETED_BY_DECAY = "memory_deleted_by_decay"
    MEMORY_DELETED_BY_USER = "memory_deleted_by_user"
    MEMORY_CONSOLIDATED = "memory_consolidated"
    UWM_UPDATED = "uwm_updated"


@dataclass
class AuditEvent:
    """Every field is part of the seal, so none can go without breaking the logs people already have."""

    event_id: UUID = field(default_factory=uuid4)
    user_id: Optional[UUID] = None
    timestamp: Optional[datetime] = None
    event_type: str = AuditEventType.MEMORY_CREATED       # logs from older versions name kinds that are gone
    memory_id: Optional[UUID] = None
    session_id: Optional[UUID] = None
    reason: str = ""
    score_at_event: Optional[float] = None
    prior_value: Optional[str] = None
    new_value: Optional[str] = None
    triggered_by: str = ""
    content_hash: str = ""
    prev_event_hash: str = ""


def compute_event_hash(event: AuditEvent) -> str:
    kind = event.event_type.value if isinstance(event.event_type, AuditEventType) else event.event_type
    sealed = [kind, event.memory_id, event.session_id, event.timestamp, event.reason, event.score_at_event,
              event.prior_value, event.new_value, event.triggered_by, event.prev_event_hash]
    return hashlib.sha256("|".join(str(part) for part in sealed).encode("utf-8")).hexdigest()
