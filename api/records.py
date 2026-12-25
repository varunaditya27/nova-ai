"""Persisted state as the records Layers 10 and 11 read: episodes, moods and sessions by local day."""
from __future__ import annotations

from datetime import UTC, date, datetime

from backend.layer10_longitudinal.schemas import EmotionalRecord, EpisodicRecord, SessionRecord

EPOCH = datetime(2000, 1, 1, tzinfo=UTC)


def episodic_records(app, since: datetime = EPOCH) -> list[EpisodicRecord]:
    return [EpisodicRecord(
        episode_id=str(e.memory_id), date=app.clock.today(e.created_at), title=e.summary[:120],
        importance_score=e.importance_score, emotional_intensity=abs(e.emotion_vector.valence),
        topics=list(e.topic_tags)) for e in app.memories.recent_episodic(app.default_user_id, since)]


def emotional_records(app, since: datetime = EPOCH) -> list[EmotionalRecord]:
    """One per message the user sent, from Layer 3's reading of it."""
    return [EmotionalRecord(
        date=app.clock.today(mood.created_at), valence=mood.emotion_vector.valence,
        primary_emotion=mood.emotion_vector.dominant_label, arousal=mood.emotion_vector.arousal,
        emotional_intensity=min(1.0, max(abs(mood.emotion_vector.valence), mood.emotion_vector.arousal)))
        for mood in app.messages.moods_since(since)]


def session_records(app, since: datetime = EPOCH) -> list[SessionRecord]:
    """A session is a stretch of conversation; its length is last message minus first."""
    return [SessionRecord(session_id=key, date=app.clock.today(start),
                          duration_mins=max(1.0, (end - start).total_seconds() / 60))
            for key, start, end in app.messages.sessions_since(since)]


def narrator(app):
    """Layer 10's writing voice: warm enough to read, constrained to JSON so it can be stored."""
    return lambda system, prompt: app.llm_clients["system2"].complete(
        prompt, system=system, temperature=0.4, max_tokens=450, json_mode=True)


def began_on(app) -> date | None:
    """The day they first spoke, on the user's calendar."""
    first = app.messages.first()
    return app.clock.today(first["created_at"]) if first else None
