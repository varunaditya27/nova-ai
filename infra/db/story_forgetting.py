"""Taking a forgotten memory out of the longer story (Layer 10)."""
from __future__ import annotations

import infra.db.models as m
from backend.layer10_longitudinal.schemas import WeeklySummary
from infra.db.engine import session_scope
from infra.db.memory_serde import from_jsonable, to_jsonable

WEEK_REDACTED = "I took something out of this week because you asked me to."
YEAR_REDACTED = "I took something out of this year because you asked me to."


def _built_on(payload: dict, memory_ids: set[str]) -> bool:
    """Whether these words were written from one of them. Weeks from older versions name only their main moment."""
    named = (payload.get("most_emotionally_significant_moment") or {}).get("episode_ids") or []
    return bool(memory_ids & {str(i) for i in [*(payload.get("backing_episode_ids") or []), *named]})


def _redact_weeks(s, user_id: str, memory_ids: set[str]) -> list:
    """The first day of each week that lost its words."""
    days = []
    for row in s.query(m.LongitudinalSummary).filter_by(user_id=user_id, period="weekly"):
        if _built_on(row.payload, memory_ids):
            week = from_jsonable(WeeklySummary, dict(row.payload))
            row.payload = to_jsonable(WeeklySummary(
                user_id=week.user_id, week_start_date=week.week_start_date, week_end_date=week.week_end_date,
                summary_id=week.summary_id, session_count=week.session_count, average_mood=week.average_mood,
                week_narrative=WEEK_REDACTED))
            days.append(week.week_start_date)
    return days


def forget_backing(session_factory, store, user_id, memory_ids: set[str]) -> int:
    """A look back built on one of these memories goes; a week, or a year that week was part of, loses its words; a chapter
    loses them too, and the chapter job writes it again without."""
    with session_scope(session_factory) as s:
        gone = [r for r in s.query(m.Retrospective).filter_by(user_id=str(user_id)) if _built_on(r.payload, memory_ids)]
        for row in gone:
            s.delete(row)
        weeks = _redact_weeks(s, str(user_id), memory_ids)
    touched = len(gone) + len(weeks)
    for year in store.years():
        if any(year.starts <= day <= year.ends if year.starts else day.year in (year.year, year.year + 1) for day in weeks):
            year.year_narrative = YEAR_REDACTED
            store.save_year_in_review(year)
            touched += 1
    arc = store.load_narrative_arc()
    for chapter in arc.chapters if arc else []:
        kept = [x for x in chapter.defining_moments if not memory_ids & set(x.episode_ids)]
        if len(kept) != len(chapter.defining_moments) or memory_ids & set(chapter.backing_episode_ids):
            chapter.defining_moments, chapter.narrative_summary, chapter.growth_observed = kept, "", []
            touched += 1
    if arc and touched:
        store.save_narrative_arc(arc)
    return touched
