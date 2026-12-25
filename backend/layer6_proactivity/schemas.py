"""A message Nova might send first, from the day there is a reason for it to the day it is answered."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional
from uuid import uuid4


class ProactiveItemType(str, Enum):
    THREAD_FOLLOW_UP = "thread_follow_up"                          # a day they told her about has passed
    EMOTIONAL_CHECK_IN = "emotional_check_in"                      # they left after a hard talk and have been quiet
    SILENCE_BREAK = "silence_break"                                # they have been gone much longer than usual
    GOAL_CHECK_IN = "goal_check_in"                                # a date on a goal is near
    UPCOMING_DATE_REMINDER = "upcoming_date_reminder"              # a day of theirs has come round
    RETROSPECTIVE_REFLECTION = "retrospective_reflection"          # she has written a look back
    BEHAVIORAL_PATTERN_SURFACING = "behavioral_pattern_surfacing"  # something she has noticed over weeks


class ItemStatus(str, Enum):
    PENDING = "pending"
    SENT = "sent"
    RESPONDED = "responded"
    EXPIRED = "expired"


@dataclass
class ProactiveItem:
    item_id: str = field(default_factory=lambda: str(uuid4()))
    item_type: str = ProactiveItemType.THREAD_FOLLOW_UP.value
    content_basis: str = ""                 # what it is about, a note to herself
    felt: str = ""                          # how they were about it when they told her: "anxiety", "joy"
    source_goal_id: Optional[str] = None
    status: str = ItemStatus.PENDING.value
    created_at: Optional[datetime] = None
    earliest_send_time: Optional[datetime] = None
    expiry_time: Optional[datetime] = None
    send_attempt_count: int = 0             # times no good wording came
    generated_message: str = ""             # what she actually sent
    sent_at: Optional[datetime] = None


@dataclass(frozen=True)
class Timing:
    """Everything about right now that decides whether to write."""

    now: datetime
    part_of_day: str = "afternoon"
    usual_parts: dict[str, float] = field(default_factory=dict)       # share of their messages in each; {} if unknown
    minutes_since_last_message: int = 9999
    last_sent_at: Optional[datetime] = None
    sent_today: int = 0
    min_gap_hours: float = 48.0             # grows when messages go unanswered
    mood: str = "stable_neutral"            # Layer 3's label for the last two weeks
    after_crisis: bool = False
    stage: str = "developing"
    enabled: bool = True
    quiet_until: Optional[datetime] = None
    answered: dict[str, tuple[int, int]] = field(default_factory=dict)      # by type: (answered, sent), lately

    @property
    def days_silent(self) -> int:
        return self.minutes_since_last_message // 1440
