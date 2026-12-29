"""What keeps coming round for them: a harder day, a harder hour, a subject they return to, one that lifts them or weighs
on them. Counted in days, not messages: one long Monday is not "Mondays"."""

from __future__ import annotations

from collections import defaultdict
from collections.abc import Hashable, Iterable, Sequence
from datetime import date, timedelta

from backend.layer10_longitudinal.schemas import BehavioralPattern, EmotionalRecord, EpisodicRecord, PatternType

_Kind = PatternType
_DAYS, _TOPIC_DAYS = 5, 5  # different days before it means anything
_LOWER = 0.2
_STRONGLY = 0.3
_WEEKS = timedelta(weeks=4)
_HOURS = {
    "late_night": "Late nights",
    "early_morning": "Early mornings",
    "morning": "Mornings",
    "afternoon": "Afternoons",
    "evening": "Evenings",
    "night": "Nights",
}


def _by_day(pairs: Iterable[tuple[Hashable, date, float]]) -> dict[Hashable, list[float]]:
    """For each key, one average per day it occurred on."""
    days: dict[Hashable, dict[date, list[float]]] = defaultdict(lambda: defaultdict(list))
    for key, day, value in pairs:
        days[key][day].append(value)
    return {key: [sum(v) / len(v) for v in on.values()] for key, on in days.items()}


def _mean(values: Sequence[float]) -> float:
    return sum(values) / len(values)


def _harder(pairs: list[tuple[str, date, float]], usual: float) -> list[str]:
    return [key for key, days in _by_day(pairs).items() if len(days) >= _DAYS and _mean(days) < usual - _LOWER]


def find_rhythms(moods: Sequence[EmotionalRecord], episodes: Sequence[EpisodicRecord]) -> list[BehavioralPattern]:
    found = []
    if moods:
        usual = _mean([v for days in _by_day(("all", m.date, m.valence) for m in moods).values() for v in days])
        for day in _harder([(f"{m.date:%A}", m.date, m.valence) for m in moods], usual):
            found.append(
                BehavioralPattern(f"{day}s tend to be harder for them than other days.", _Kind.EMOTIONAL_CYCLE.value, day)
            )
        for part in _harder([(m.part_of_day, m.date, m.valence) for m in moods if m.part_of_day in _HOURS], usual):
            found.append(
                BehavioralPattern(
                    f"{_HOURS[part]} tend to be harder for them than the rest of the day.", _Kind.ENERGY_RHYTHM.value, part
                )
            )
    feel = _by_day((t, e.date, e.valence) for e in episodes for t in e.topics)
    for topic, days in feel.items():
        when = [e.date for e in episodes if topic in e.topics]
        if len(days) < _TOPIC_DAYS or max(when) - min(when) < _WEEKS:
            continue
        kind, says = (
            (_Kind.LIGHTS_UP, f"They light up when they talk about {topic}.")
            if _mean(days) >= _STRONGLY
            else (_Kind.WEIGHS_ON_THEM, f"{topic.capitalize()} keeps weighing on them.")
            if _mean(days) <= -_STRONGLY
            else (_Kind.TOPIC_RECURRENCE, f"They keep coming back to {topic}.")
        )
        found.append(BehavioralPattern(says, kind.value, topic))
    return found
