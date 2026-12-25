"""Chapters. Where one ends is read off what happened, never decided by the calendar: a new job, a move, a loss."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date, timedelta

from backend.layer10_longitudinal.narration import NarrateFn, average, compare, dated, narrate, text, texts, weightiest
from backend.layer10_longitudinal.schemas import (
    EmotionalRecord,
    EpisodicRecord,
    LifeChapter,
    LifeEvent,
    NarrativeArc,
    NarrativeMoment,
)

_OPENS_ONE = {
    "career_transition",
    "educational_transition",
    "relational_major",
    "geographic_relocation",
    "major_loss",
    "health_major",
}
_SHORTEST = timedelta(days=21)
_DEFINING = 0.7


def boundaries(events: Sequence[LifeEvent], began: date) -> list[date]:
    """The days a new chapter starts. Something big within three weeks of the last start belongs to that chapter."""
    starts = [began]
    for day in sorted(e.event_date for e in events if e.category in _OPENS_ONE):
        if day - starts[-1] >= _SHORTEST:
            starts.append(day)
    return starts


def build_arc(user_id: str, began: date, events: Sequence[LifeEvent]) -> NarrativeArc:
    starts, chapters = boundaries(events, began), []
    for start, end in zip(starts, [*starts[1:], None]):
        within = sorted(
            (e for e in events if start <= e.event_date and (end is None or e.event_date < end)), key=lambda e: e.event_date
        )
        chapters.append(
            LifeChapter(
                title=within[0].title if within else "A new chapter",
                start_date=start,
                end_date=end,
                is_current=end is None,
                life_events=[e.event_id for e in within],
            )
        )
    return NarrativeArc(user_id=user_id, chapters=chapters)


def _how_it_went(moods: Sequence[EmotionalRecord]) -> str:
    """The first third of the chapter next to the last."""
    third = len(moods) // 3
    changed = compare(average(moods[-third:]), average(moods[:third])) if third else ""
    return f"They have sounded {changed} lately than when it began." if changed else ""


def write_chapter(
    chapter: LifeChapter,
    *,
    episodes: Sequence[EpisodicRecord],
    moods: Sequence[EmotionalRecord],
    events: Sequence[LifeEvent],
    goals: Sequence[str],
    narrate_fn: NarrateFn,
) -> None:
    """Fill in the words. Everything given lies within the chapter; ``goals``: how each stands, in words."""
    these = weightiest(episodes)
    chapter.backing_episode_ids = [e.episode_id for e in these]
    chapter.defining_moments = [
        NarrativeMoment(e.date, e.title, [e.episode_id]) for e in these if e.importance_score >= _DEFINING
    ]
    happened = [f"{e.event_date:%d %B %Y}: {e.title}" for e in sorted(events, key=lambda e: e.event_date)]
    evidence = [*happened, *dated(these)]
    written = narrate(
        narrate_fn,
        f"Write {'the current' if chapter.is_current else 'a finished'} chapter of their life, which began "
        f"{chapter.start_date:%d %B %Y}: three to five sentences, and a title of two to five words that fits no other.",
        [*evidence, *goals, _how_it_went(sorted(moods, key=lambda m: m.date))] if evidence else [],
        '{"title": str, "summary": the entry, "theme": two or three words, "growth": [what changed, if anything]}',
    )
    named = list(dict.fromkeys([e.title for e in events] + [m.title for m in chapter.defining_moments]))[:6]
    chapter.title = text(written.get("title")) or chapter.title
    chapter.primary_theme = text(written.get("theme")) or chapter.primary_theme
    chapter.growth_observed = texts(written.get("growth")) or chapter.growth_observed
    chapter.narrative_summary = text(written.get("summary")) or (
        "In this chapter: " + "; ".join(t.rstrip(".") for t in named) + "." if named else "This chapter is just beginning."
    )
