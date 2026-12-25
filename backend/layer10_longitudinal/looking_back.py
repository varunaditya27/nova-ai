"""A look back: what was going on then, and what is different now. Only from what is on record at both ends."""

from __future__ import annotations

from collections.abc import Sequence
from datetime import date, timedelta

from backend.layer10_longitudinal.narration import NarrateFn, average, compare, dated, narrate, text, texts, weightiest
from backend.layer10_longitudinal.schemas import (
    EmotionalRecord,
    EpisodicRecord,
    RetrospectivePacket,
    WeeklySummary,
    YearInReview,
)

ONE_YEAR_AGO = "one_year_ago"
_AROUND = timedelta(days=14)


def look_back(
    user_id: str,
    then: date,
    today: date,
    *,
    occasion: str,
    episodes: Sequence[EpisodicRecord],
    moods: Sequence[EmotionalRecord],
    goals_then: Sequence[str],
    since: Sequence[str],
    narrate_fn: NarrateFn,
) -> RetrospectivePacket:
    """``goals_then``: what they were working toward. ``since``: what has become of it, in words."""

    def near(day: date, records):
        return [r for r in records if abs(r.date - day) <= _AROUND]

    back_then, lately = weightiest(near(then, episodes), 8), weightiest(near(today, episodes), 5)
    changed = compare(average(near(today, moods)), average(near(then, moods)))
    written = narrate(
        narrate_fn,
        f"{occasion}. Look back to around {then:%d %B %Y} from today, {today:%d %B %Y}: two to four sentences on what "
        "was going on then, and what is different now if the evidence says so.",
        [
            *(f"Then, {line}" for line in dated(back_then)),
            *(f"Goal back then: {g}" for g in goals_then),
            *(f"Now, {line}" for line in dated(lately)),
            *(f"Since then: {s}" for s in since),
            f"They sound {changed} now than they did then." if changed else "",
        ]
        if back_then
        else [],
        '{"headline": under 8 words, "narrative": the entry, "questions": [one question worth thinking about]}',
    )
    return RetrospectivePacket(
        user_id=user_id,
        retrospective_type=ONE_YEAR_AGO,
        reference_date=then,
        headline=text(written.get("headline")) or f"{occasion}.",
        narrative_reflection=text(written.get("narrative"))
        or (
            "Around then you told me: " + "; ".join(e.title.rstrip(".") for e in back_then[:3]) + "."
            if back_then
            else "I don't have anything written down from then."
        ),
        reflection_questions=texts(written.get("questions"), 2),
        backing_episode_ids=[e.episode_id for e in [*back_then, *lately]],
    )


def year_in_review(
    user_id: str, starts: date, ends: date, *, weeks: Sequence[WeeklySummary], goals: Sequence[str], narrate_fn: NarrateFn
) -> YearInReview:
    """``goals``: what became of each, in words."""
    these = sorted((w for w in weeks if starts <= w.week_start_date <= ends), key=lambda w: w.week_start_date)
    felt = [w for w in these if w.average_mood is not None]
    hardest, best = (
        min(felt, key=lambda w: w.average_mood, default=None),
        max(felt, key=lambda w: w.average_mood, default=None),
    )
    step = max(1, len(these) // 30)  # spread over the whole year, not its last months
    written = narrate(
        narrate_fn,
        f"Write the entry for the whole year from {starts:%d %B %Y} to {ends:%d %B %Y}: four to six sentences, in the "
        "order things happened.",
        [
            *(f"Week of {w.week_start_date:%d %B}: {w.week_narrative}" for w in these[::step]),
            *goals,
            *(
                [
                    f"They sounded lowest in the week of {hardest.week_start_date:%d %B} and best in the week of "
                    f"{best.week_start_date:%d %B}."
                ]
                if hardest is not best
                else []
            ),
        ],
        '{"summary": the entry}',
    )
    return YearInReview(
        user_id=user_id,
        year=starts.year,
        starts=starts,
        ends=ends,
        year_narrative=text(written.get("summary")) or "A whole year of talking. " + " ".join(goals[:5]),
    )
