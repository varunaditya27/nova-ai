"""SC-4 — Retrospective Engine (architecture doc §6).

Generates time-anchored "look back" reflections (one week / month / year ago, milestones,
Year in Review). Reflections are grounded in specific episodic memories (`backing_episode_ids`)
and never fabricate (§13.3). Interpretive prose comes from ``narration.py`` with a grounded
factual fallback; surfacing windows and priorities are deterministic.

Static tables live in ``retrospective_tables.py``; then/now comparison and parsing helpers live
in ``retrospective_helpers.py``.
"""

from __future__ import annotations

from datetime import date, datetime, timezone
from typing import Optional

from backend.layer10_longitudinal.narration import NarrateFn, dated, narrate
from backend.layer10_longitudinal.retrospective_helpers import (
    as_date,
    build_then_vs_now,
    nearest_weekly_summary,
)
from backend.layer10_longitudinal.retrospective_tables import (
    LABELS,
    SURFACING_WINDOWS,
    compute_surfacing_priority,
)
from backend.layer10_longitudinal.schemas import RetrospectivePacket, YearInReview

__all__ = [
    "SURFACING_WINDOWS", "compute_surfacing_priority", "build_then_vs_now",
    "generate_retrospective", "generate_year_in_review",
]


def generate_retrospective(
    retrospective_type: str,
    reference_date: date,
    current_date: date,
    narrative_arc,
    weekly_summaries: list,
    progress_record,
    goals: list,
    episodic_memories: list,
    narrate_fn: Optional[NarrateFn] = None,
) -> RetrospectivePacket:
    """Generate a time-anchored retrospective packet (architecture doc §6.3)."""
    then_episodes = [e for e in episodic_memories
                     if abs((e.date - reference_date).days) <= 14]
    then_goals = [g for g in goals if (as_date(getattr(g, "created_at", None)) or current_date)
                  <= reference_date]
    current_goals = [g for g in goals if getattr(g, "status", "") == "active"]
    then_summary = nearest_weekly_summary(weekly_summaries, reference_date)
    then_vs_now = build_then_vs_now(then_episodes, then_summary, then_goals, progress_record, current_goals)

    growth_highlights = []
    if getattr(progress_record, "avg_valence_4w", 0.0) > 0.1:
        growth_highlights.append("Emotional wellbeing has trended positive recently.")

    label = LABELS.get(retrospective_type, "Looking back")
    written = narrate(
        narrate_fn, f"Look back to around {reference_date:%d %B %Y} from today, {current_date:%d %B %Y}: two "
        "to four sentences on what was going on then, and what is different now if the evidence says so.",
        [*(f"Then, {line}" for line in dated(then_episodes)),
         *(f"Goal back then: {g.title}" for g in then_goals),
         *(f"Goal now: {g.title}" for g in current_goals)] if then_episodes else [],
        '{"headline": under 8 words, "narrative": the entry, "questions": [one question worth thinking about]}')
    headline = str(written.get("headline") or "").strip() or f"{label}."
    narrative = str(written.get("narrative") or "").strip() or (
        "Around then you told me: " + "; ".join(e.title.rstrip(".") for e in then_episodes[:3]) + "."
        if then_episodes else "I don't have anything written down from then.")
    questions = [q for q in written.get("questions") or [] if isinstance(q, str)][:2]

    significance = max((getattr(e, "importance_score", 0.0) for e in then_episodes), default=0.5)
    priority = compute_surfacing_priority(retrospective_type, significance, len(growth_highlights))

    return RetrospectivePacket(
        user_id=getattr(narrative_arc, "user_id", ""), retrospective_type=retrospective_type,
        reference_date=reference_date, generated_at=datetime.now(timezone.utc), headline=headline,
        narrative_reflection=narrative, then_vs_now=then_vs_now,
        growth_highlights=growth_highlights, reflection_questions=questions,
        backing_episode_ids=[e.episode_id for e in then_episodes],
        surfacing_priority=priority,
        surfacing_window_days=SURFACING_WINDOWS.get(retrospective_type, 7))


def generate_year_in_review(
    user_id: str,
    year_start: date,
    year_end: date,
    narrative_arc,
    all_weekly_summaries: list,
    progress_record,
    goals: list,
    narrate_fn: Optional[NarrateFn] = None,
) -> YearInReview:
    """Annual synthesis — the highest-stakes Layer 10 output (architecture doc §6.4)."""
    def _in_year(d):
        return d is not None and year_start <= d <= year_end

    # Layer 7's real GoalStatus terminal value is "completed", not "achieved" -- see
    # progress_tracker.py's compute_progress_snapshot for the same fix and why it matters.
    started = [g for g in goals if _in_year(as_date(getattr(g, "created_at", None)))]
    achieved = [g for g in goals if getattr(g, "status", "") == "completed"
                and _in_year(as_date(getattr(g, "status_changed_at", None)))]
    abandoned = [g for g in goals if getattr(g, "status", "") == "abandoned"
                 and _in_year(as_date(getattr(g, "status_changed_at", None)))]
    ongoing = [g for g in goals if getattr(g, "status", "") == "active"]

    year_weeklies = [w for w in all_weekly_summaries
                     if year_start <= w.week_start_date <= year_end and w.emotional_summary]
    hardest = min(year_weeklies, key=lambda w: w.emotional_summary.avg_valence, default=None)
    best = max(year_weeklies, key=lambda w: w.emotional_summary.avg_valence, default=None)

    written = narrate(
        narrate_fn, f"Write the entry for the whole year from {year_start:%d %B %Y} to {year_end:%d %B %Y}: "
        "four to six sentences, in the order things happened.",
        [*(f"Week of {w.week_start_date:%d %B}: {w.week_narrative}" for w in year_weeklies[-30:]),
         *(f"Reached a goal: {g.title}" for g in achieved), *(f"Let a goal go: {g.title}" for g in abandoned)],
        '{"summary": the entry}')

    return YearInReview(
        user_id=user_id, year=year_start.year,
        chapter_count=len(getattr(narrative_arc, "chapters", []) or []),
        total_sessions=sum(w.session_count for w in year_weeklies),
        goals_set=len(started), goals_achieved=len(achieved), goals_abandoned=len(abandoned),
        goals_carrying_forward=len(ongoing),
        hardest_period_summary=hardest.week_narrative if hardest else None,
        best_period_summary=best.week_narrative if best else None,
        year_narrative=str(written.get("summary") or "").strip()
        or f"A year with {len(started)} goals set and {len(achieved)} reached.")
