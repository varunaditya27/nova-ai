"""What they are working toward, and the story of how it has gone."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional
from uuid import uuid4


class GoalStatus(str, Enum):
    TENTATIVE = "tentative"
    ACTIVE = "active"
    ON_TRACK = "on_track"
    AT_RISK = "at_risk"
    PAUSED = "paused"
    ABANDONED = "abandoned"
    COMPLETED = "completed"
    ARCHIVED = "archived"


OPEN = (GoalStatus.ACTIVE.value, GoalStatus.ON_TRACK.value, GoalStatus.AT_RISK.value)


class GoalEventType(str, Enum):
    PROGRESS_POSITIVE = "progress_positive"
    PROGRESS_NEGATIVE = "progress_negative"
    HABIT_CHECKED = "habit_checked"
    COMPLETED = "completed"
    ABANDONED = "abandoned"


class NoteKind(str, Enum):
    WHY = "why"                            # why they want it
    IN_THE_WAY = "in_the_way"
    HELPS = "helps"                        # what they found works


@dataclass
class GoalNote:
    kind: str
    text: str
    said_at: datetime
    source_message_id: str = ""


@dataclass
class Milestone:
    milestone_id: str = field(default_factory=lambda: str(uuid4()))
    title: str = ""
    description: str = ""
    target_date: Optional[datetime] = None
    status: str = "pending"                # pending | reached
    reached_at: Optional[datetime] = None
    progress_weight: float = 0.25


@dataclass
class Habit:
    title: str = ""
    frequency: str = "weekly"              # daily | weekly
    target_count_per_period: int = 1
    current_streak: int = 0
    best_streak: int = 0
    total_check_ins: int = 0
    last_checked_in: Optional[datetime] = None


@dataclass
class GoalEvent:
    event_type: str
    timestamp: datetime
    source_message_id: str = ""
    evidence_text: str = ""                # rows written before source_message_id existed


@dataclass
class Goal:
    goal_id: str = field(default_factory=lambda: str(uuid4()))
    title: str = ""
    description: str = ""                  # written by hand on the goals page
    raw_statement: str = ""                # what they said
    source_message_id: str = ""
    created_at: Optional[datetime] = None
    last_mentioned_at: Optional[datetime] = None
    status: str = GoalStatus.TENTATIVE.value
    status_changed_at: Optional[datetime] = None
    deadline: Optional[datetime] = None
    deadline_description: Optional[str] = None       # "by June", in their words
    metric_description: Optional[str] = None         # how they measure it
    progress_score: float = 0.0
    notes: list[GoalNote] = field(default_factory=list)
    milestones: list[Milestone] = field(default_factory=list)
    habits: list[Habit] = field(default_factory=list)
    signal_events: list[GoalEvent] = field(default_factory=list)

    def noted(self, kind: NoteKind) -> list[str]:
        return [n.text for n in self.notes if n.kind == kind.value]
