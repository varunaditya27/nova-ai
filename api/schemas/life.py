"""Their life as Nova holds it: today, goals, people, weeks, and how the two of them are doing."""
from __future__ import annotations

from typing import Optional

from pydantic import BaseModel


class HomeOut(BaseModel):
    greeting: str                            # "Good evening"
    current_chapter: Optional[str] = None    # latest longitudinal narrative/theme
    relationship_stage: str = "new"
    last_interaction_at: Optional[str] = None
    weather: str = "clear"                   # relationship "weather" from recency
    active_goals: int = 0
    top_proactive: Optional[str] = None      # what Nova said first and is waiting to hear about
    cold_start_active: bool = False
    message_count: int = 0
    name: Optional[str] = None               # what the user goes by, once Nova has learned it


class CalendarOut(BaseModel):
    start: Optional[str] = None
    end: Optional[str] = None
    days: dict = {}                          # {"2026-07-07": 12, ...} message counts per day


class MuseumEntryOut(BaseModel):
    label: str                               # "First conversation", "First milestone", …
    content: str = ""
    when: Optional[str] = None


class MuseumOut(BaseModel):
    entries: list[MuseumEntryOut] = []


class GoalCreate(BaseModel):
    title: str
    description: str = ""


class GoalUpdate(BaseModel):
    status: str | None = None
    progress_score: float | None = None


class MilestoneOut(BaseModel):
    milestone_id: str = ""
    title: str
    target_date: Optional[str] = None
    status: str = "pending"
    reached_at: Optional[str] = None


class HabitOut(BaseModel):
    title: str
    frequency: str = "weekly"
    times: int = 1                           # in each day or week
    current_streak: int = 0
    best_streak: int = 0
    total_check_ins: int = 0


class GoalOut(BaseModel):
    goal_id: str
    title: str
    status: str
    progress_score: float = 0.0
    description: str = ""
    deadline: Optional[str] = None
    deadline_description: Optional[str] = None
    milestones: list[MilestoneOut] = []
    habits: list[HabitOut] = []
    why: list[str] = []                      # in their words, oldest first
    in_the_way: list[str] = []
    helps: list[str] = []
    measure: Optional[str] = None


class LongitudinalSummaryOut(BaseModel):
    summary_id: str
    week_start_date: Optional[str] = None
    week_end_date: Optional[str] = None
    session_count: int = 0
    dominant_theme: str = ""
    week_narrative: str = ""
    standout: str = ""                       # one small thing she noticed
    new_topics: list[str] = []
    goals_moved: list[str] = []
    compared: str = ""                       # lighter | heavier than the week before


class MomentOut(BaseModel):
    date: str
    title: str


class ChapterOut(BaseModel):
    chapter_id: str
    title: str
    start_date: str
    end_date: Optional[str] = None
    is_current: bool = False
    narrative: str = ""
    growth: list[str] = []
    theme: str = ""
    moments: list[MomentOut] = []


class LookBackOut(BaseModel):
    packet_id: str
    kind: str
    headline: str
    narrative: str
    questions: list[str] = []
    reference_date: Optional[str] = None


class RelationshipOut(BaseModel):
    stage: str
    total_sessions: int = 0
    total_messages_exchanged: int = 0
    tie_strength: float = 0.0
    vulnerability_moments: int = 0           # conversations in which they told Nova something hard
    # Learned communication-style calibration (Layer 4/5 persona learning).
    formality_preference: float = 0.5
    response_length_preference: float = 0.5
    question_tolerance: float = 0.5
    unsolicited_advice_tolerance: float = 0.5


class PersonOut(BaseModel):
    person_id: str
    display_name: str
    relationship_type: str
    role: Optional[str] = None               # "sister", "lab partner": the word they used
    notes: list[str] = []
    relationship_valence: float = 0.0
    valence_trend: float = 0.0
    interaction_frequency: str = "unknown"
    is_support_source: bool = False
    active_conflict: bool = False
    mention_count: int = 0
    first_mentioned: Optional[str] = None
    last_mentioned: Optional[str] = None


class SocialEventOut(BaseModel):
    event_id: str
    event_type: str
    summary: str = ""
    event_valence: float = 0.0
    event_timestamp: Optional[str] = None
    is_resolved: bool = False


class SocialPatternOut(BaseModel):
    pattern_id: str
    pattern_type: str
    plain_language_description: str = ""
    pattern_confidence: float = 0.0
    is_active: bool = True


class PersonEdit(BaseModel):
    display_name: Optional[str] = None
    relationship_type: Optional[str] = None
    role: Optional[str] = None


class PersonDetailOut(PersonOut):
    recent_events: list[SocialEventOut] = []
    active_patterns: list[SocialPatternOut] = []
