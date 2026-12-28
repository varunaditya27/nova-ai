"""What is on record, in the shape Layers 10 and 11 read it: by the user's own calendar, and in words."""

from __future__ import annotations

import re
from datetime import UTC, date, datetime, timedelta

from backend.layer7_goals import GoalEventType, GoalStatus, moved
from backend.layer10_longitudinal.schemas import EmotionalRecord, EpisodicRecord

EPOCH = datetime(2000, 1, 1, tzinfo=UTC)
_MOVED = {
    GoalEventType.COMPLETED: "They did it",
    GoalEventType.ABANDONED: "They let this go",
    GoalEventType.PROGRESS_NEGATIVE: "A setback on",
    GoalEventType.PROGRESS_POSITIVE: "Progress on",
    GoalEventType.HABIT_CHECKED: "Kept at it",
}


def episodic_records(app, since: datetime = EPOCH) -> list[EpisodicRecord]:
    return [
        EpisodicRecord(
            episode_id=str(e.memory_id),
            date=app.clock.today(e.created_at),
            title=e.summary[:160],
            importance_score=e.importance_score,
            valence=e.emotion_vector.valence,
            topics=list(e.topic_tags),
        )
        for e in app.memories.recent_episodic(app.default_user_id, since)
    ]


def emotional_records(app, since: datetime = EPOCH) -> list[EmotionalRecord]:
    """One per message the user sent, from Layer 3's reading of it."""
    return [
        EmotionalRecord(
            date=app.clock.today(mood.created_at),
            valence=mood.emotion_vector.valence,
            part_of_day=app.clock.band(mood.created_at),
            primary_emotion=mood.emotion_vector.dominant_label,
        )
        for mood in app.messages.moods_since(since)
    ]


def talked_on(app, start: date, end: date) -> list[date]:
    """The day of each sitting between two days, both included."""
    days = [app.clock.today(began) for _, began, _ in app.messages.sessions_since(app.clock.at(start, 0))]
    return [d for d in days if start <= d <= end]


def goals_moved(app, start: date, end: date) -> list[str]:
    """What happened to their goals between two days, both included, in words."""
    if end >= date.max:
        end = app.clock.today()
    first, last = app.clock.at(start, 0), app.clock.at(end + timedelta(days=1), 0)
    goals = app.goals.load_by_status([s.value for s in GoalStatus])
    return [f"{_MOVED[kind]}: {g.title}" for g in goals if (kind := moved(g, first, last)) is not None]


def narrator(app):
    """Layer 10's writing voice: warm enough to read, constrained to JSON so it can be stored.

    Their name becomes "you" in the evidence first: told "Dev teaches maths", it wrote about Dev to Dev."""
    def write(system: str, history: list, prompt: str) -> str:
        name = app.their_name()
        if name:
            prompt = re.sub(rf"\b{re.escape(name)}'s\b", "your", prompt)
            prompt = re.sub(rf"\b{re.escape(name)}\b", "you", prompt)
        return app.llm_clients["system2"].complete(
            prompt, system=system, history=history, temperature=0.4, max_tokens=450, json_mode=True)

    return write


def began_on(app) -> date | None:
    """The day they first spoke, on the user's calendar."""
    first = app.messages.first()
    return app.clock.today(first["created_at"]) if first else None
