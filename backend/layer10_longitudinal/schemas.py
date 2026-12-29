"""The longer story. Everything Nova writes keeps the ids of the memories it was written from, so that forgetting one
reaches the words too."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import date, datetime
from enum import Enum
from typing import Optional


# ── What the writing is made from ────────────────────────────────────────────
@dataclass(frozen=True)
class EmotionalRecord:
    """How one message read."""

    date: date
    valence: float = 0.0
    part_of_day: str = ""
    primary_emotion: str = "neutral"


@dataclass(frozen=True)
class EpisodicRecord:
    """A moment, on the user's own calendar."""

    episode_id: str
    date: date
    title: str = ""
    importance_score: float = 0.0
    valence: float = 0.0
    topics: list[str] = field(default_factory=list)


@dataclass
class LifeEvent:
    event_id: str
    user_id: str
    title: str
    category: str                          # career_transition, educational_transition, relational_major,
    event_date: date                       # geographic_relocation, major_loss, health_major or other
    source_message_id: str = ""


# ── What Nova writes ─────────────────────────────────────────────────────────
@dataclass
class WeeklySummary:
    user_id: str
    week_start_date: date
    week_end_date: date
    summary_id: str = field(default_factory=lambda: uuid.uuid4().hex)
    session_count: int = 0
    dominant_theme: str = ""
    new_topics: list[str] = field(default_factory=list)            # never talked about before this week
    goals_moved: list[str] = field(default_factory=list)           # "Progress on: run 5k"
    compared: str = ""                                             # lighter | heavier than the week before
    average_mood: Optional[float] = None
    week_narrative: str = ""
    standout: str = ""                                             # one small thing she noticed
    backing_episode_ids: list[str] = field(default_factory=list)


@dataclass
class NarrativeMoment:
    date: date
    title: str
    episode_ids: list[str] = field(default_factory=list)


@dataclass
class LifeChapter:
    title: str
    start_date: date
    end_date: Optional[date] = None
    is_current: bool = False
    chapter_id: str = field(default_factory=lambda: uuid.uuid4().hex)
    primary_theme: str = ""
    narrative_summary: str = ""
    growth_observed: list[str] = field(default_factory=list)
    defining_moments: list[NarrativeMoment] = field(default_factory=list)
    life_events: list[str] = field(default_factory=list)           # ids
    backing_episode_ids: list[str] = field(default_factory=list)


@dataclass
class NarrativeArc:
    user_id: str
    chapters: list[LifeChapter] = field(default_factory=list)      # oldest first; the last is the one they are living in

    @property
    def current_chapter(self) -> Optional[LifeChapter]:
        return self.chapters[-1] if self.chapters else None


@dataclass
class RetrospectivePacket:
    user_id: str
    retrospective_type: str
    reference_date: date
    packet_id: str = field(default_factory=lambda: uuid.uuid4().hex)
    headline: str = ""
    narrative_reflection: str = ""
    reflection_questions: list[str] = field(default_factory=list)
    backing_episode_ids: list[str] = field(default_factory=list)


@dataclass
class YearInReview:
    user_id: str
    year: int
    starts: Optional[date] = None
    ends: Optional[date] = None
    year_narrative: str = ""


# ── What keeps coming round ──────────────────────────────────────────────────
class PatternType(str, Enum):
    EMOTIONAL_CYCLE = "emotional_cycle"            # a day of the week that is harder
    ENERGY_RHYTHM = "energy_rhythm"                # a time of day that is
    TOPIC_RECURRENCE = "topic_recurrence"
    LIGHTS_UP = "lights_up"
    WEIGHS_ON_THEM = "weighs_on_them"


@dataclass
class BehavioralPattern:
    description: str
    pattern_type: str
    about: str                                     # the day, the hour or the topic: with the type, what makes it itself
    pattern_id: str = field(default_factory=lambda: uuid.uuid4().hex)


class CalendarEntryType(str, Enum):
    LIFE_EVENT_ANNIVERSARY = "life_event_anniversary"
    NOVA_RELATIONSHIP_DAY30 = "nova_relationship_day30"
    NOVA_RELATIONSHIP_DAY100 = "nova_relationship_day100"
    NOVA_RELATIONSHIP_DAY365 = "nova_relationship_day365"          # and every year after


@dataclass
class CalendarEntry:
    user_id: str
    date: date
    entry_type: str
    title: str = ""
    entry_id: str = field(default_factory=lambda: uuid.uuid4().hex)
    associated_id: Optional[str] = None                            # the life event
    lookback_days: int = 0
    has_fired: bool = False
    fired_at: Optional[datetime] = None
