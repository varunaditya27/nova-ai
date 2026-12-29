"""One week, once it is over: what happened, what was new, what moved, and how it felt next to the week before."""

from __future__ import annotations

from collections import Counter
from collections.abc import Sequence
from datetime import date
from typing import Optional

from backend.layer10_longitudinal.narration import NarrateFn, average, compare, dated, narrate, text, weightiest
from backend.layer10_longitudinal.schemas import EmotionalRecord, EpisodicRecord, WeeklySummary

_WORTH_AN_ENTRY = 2  # sittings; below this the plain line is all there is to say
_NEW_TOPICS = 3


def _plain(days: int, topics: Sequence[str]) -> str:
    """The week without a model: true, short, in words a person would use."""
    talked = f"We talked on {'one day' if days == 1 else f'{days} days'} this week"
    if not topics:
        return f"{talked}."
    return f"{talked}, mostly about {topics[0] if len(topics) == 1 else ', '.join(topics[:-1]) + f' and {topics[-1]}'}."


def write_week(
    user_id: str,
    start: date,
    end: date,
    *,
    episodes: Sequence[EpisodicRecord],
    moods: Sequence[EmotionalRecord],
    talked_on: Sequence[date],
    goals_moved: Sequence[str],
    before: Optional[WeeklySummary],
    narrate_fn: NarrateFn,
) -> WeeklySummary:
    """``episodes`` and ``moods``: everything so far, not only this week. ``talked_on``: the day of each sitting."""
    these = weightiest(e for e in episodes if start <= e.date <= end)
    counts = Counter(t for e in episodes if start <= e.date <= end for t in e.topics)
    topics = [t for t, _ in counts.most_common(3)]
    known = {t for e in episodes if e.date < start for t in e.topics}
    new = [t for t in counts if t not in known][:_NEW_TOPICS] if known else []  # in the first week everything is new
    mood = average([m for m in moods if start <= m.date <= end])
    compared = compare(mood, before.average_mood if before else None)
    written = (
        narrate(
            narrate_fn,
            f"Write the entry for the week of {start:%d %B} to {end:%d %B}: two to four sentences.",
            [
                *dated(these),
                *goals_moved,
                *(f'They had never talked about "{t}" before.' for t in new),
                f"They sounded {compared} than the week before." if compared and these else "",
                f"What you wrote the week before: {before.week_narrative}"
                if before and before.week_narrative and these
                else "",
            ],
            '{"summary": the entry, "standout": one small thing you noticed, or null}',
        )
        if len(talked_on) >= _WORTH_AN_ENTRY
        else {}
    )
    return WeeklySummary(
        user_id=user_id,
        week_start_date=start,
        week_end_date=end,
        session_count=len(talked_on),
        dominant_theme=topics[0] if topics else "",
        new_topics=new,
        goals_moved=list(goals_moved),
        compared=compared,
        average_mood=mood,
        week_narrative=text(written.get("summary")) or _plain(len(set(talked_on)), topics),
        standout=text(written.get("standout")),
        backing_episode_ids=[e.episode_id for e in these],
    )
