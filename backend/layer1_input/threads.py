"""Open threads: something they said was coming up, to be asked about once its day has passed."""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Optional
from uuid import UUID


class ThreadStatus(str, Enum):
    UNRESOLVED = "unresolved"
    RESOLVED = "resolved"
    EXPIRED = "expired"


@dataclass
class NarrativeThread:
    thread_id: UUID
    summary: str
    created_at: datetime
    follow_up_due_at: datetime                    # when it is right to ask how it went
    status: ThreadStatus = ThreadStatus.UNRESOLVED
    emotional_weight: float = 0.0                 # how much they felt when they told Nova
    felt: str = ""                                # and what: "anxiety", "joy"
    snooze_until: Optional[datetime] = None
    source_message_id: Optional[str] = None
    times_asked: int = 0


def due_threads(unresolved: Iterable[NarrativeThread], now: datetime) -> list[NarrativeThread]:
    """The ones whose day has passed, what mattered most to them first."""
    due = [t for t in unresolved
           if t.follow_up_due_at <= now and (t.snooze_until is None or t.snooze_until <= now)]
    return sorted(due, key=lambda t: t.emotional_weight, reverse=True)
