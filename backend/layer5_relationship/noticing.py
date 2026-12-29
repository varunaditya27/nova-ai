"""Whether now is the moment to say something about the people in their life. Saying it at the wrong time is worse than
not saying it, so the default is silence, and everything is said once."""

from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Optional

from backend.layer3_reasoning import BackgroundEmotionalState, BESLabel, EmotionClassification
from backend.layer5_relationship.schemas import SocialEvent, SocialEventType, SocialGraph, SocialPattern, SocialPatternType

_ROOM_FOR_IT = {"social_coaching", "casual", "life_review"}
_TOO_NEW = {"new", "acquaintance"}
_IN_DISTRESS = -0.65
_BAD_STRETCH = {BESLabel.SIGNIFICANT_NEGATIVE_DRIFT.value, BESLabel.DETERIORATING.value}
_KIND_IN_A_BAD_STRETCH = {SocialPatternType.RECURRING_POSITIVE_REINFORCEMENT.value}
_SURE = 0.7
_AGAIN_AFTER = timedelta(days=60)
_LET_IT_REST, _STILL_FRESH = timedelta(days=2), timedelta(days=21)
_WEIGHED_ON_THEM = 0.6


@dataclass(frozen=True)
class Observation:
    line: str  # guidance for the reply, so Nova says it in her own words
    pattern: Optional[SocialPattern] = None
    event: Optional[SocialEvent] = None


def _right_moment(mode: str, emotion: EmotionClassification, stage: str, part_of_day: str) -> bool:
    return (
        mode in _ROOM_FOR_IT
        and not emotion.crisis_flag
        and emotion.valence >= _IN_DISTRESS
        and stage not in _TOO_NEW
        and part_of_day != "late_night"
    )


def _worth_saying(pattern: SocialPattern, now: datetime) -> bool:
    """Not said yet, or said long ago and it has happened again since."""
    if pattern.pattern_confidence < _SURE:
        return False
    return pattern.surfaced_at is None or (
        now - pattern.surfaced_at > _AGAIN_AFTER and pattern.last_observed > pattern.surfaced_at
    )


def _unsettled(events: Sequence[SocialEvent], now: datetime) -> Optional[SocialEvent]:
    """A fight that hurt, a few days ago, that nobody has mentioned since."""
    return next(
        (
            e
            for e in events
            if e.event_type == SocialEventType.CONFLICT_ONSET.value
            and not e.is_resolved
            and not e.asked_about
            and e.emotional_intensity > _WEIGHED_ON_THEM
            and _LET_IT_REST <= now - e.reported_timestamp <= _STILL_FRESH
        ),
        None,
    )


def something_noticed(
    graph: SocialGraph,
    patterns: Sequence[SocialPattern],
    events: Sequence[SocialEvent],
    *,
    mode: str,
    emotion: EmotionClassification,
    background: BackgroundEmotionalState,
    stage: str,
    part_of_day: str,
    now: datetime,
    ago: Callable[[datetime], str],
) -> Optional[Observation]:
    """At most one thing. ``events``: latest first. ``ago``: a moment in words."""
    if not _right_moment(mode, emotion, stage, part_of_day):
        return None
    low = background.bes_label in _BAD_STRETCH
    fight = _unsettled(events, now)
    if fight is not None and fight.person_id in graph.nodes:
        name, when = graph.nodes[fight.person_id].display_name, ago(fight.reported_timestamp)
        return Observation(
            f"Things were bad with {name} {when} ({fight.summary.rstrip('.')}) and you don't know how it is now. "
            "You could ask, once.",
            event=fight,
        )
    ready = [p for p in patterns if _worth_saying(p, now) and (not low or p.pattern_type in _KIND_IN_A_BAD_STRETCH)]
    best = max(ready, key=lambda p: p.pattern_confidence, default=None)
    if best is None:
        return None
    return Observation(
        f"Something you have noticed over time: {best.plain_language_description} Bring it up only if it "
        "fits what they just said, once, as a thought you might be wrong about.",
        pattern=best,
    )
