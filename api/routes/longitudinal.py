"""Layer 10: the weeks and chapters Nova has written, and the looks back."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from api.dependencies import get_state
from api.schemas import ChapterOut, LongitudinalSummaryOut, LookBackOut, MomentOut

router = APIRouter(prefix="/longitudinal", tags=["longitudinal"])


def _week(s) -> LongitudinalSummaryOut:
    return LongitudinalSummaryOut(
        summary_id=s.summary_id, week_start_date=s.week_start_date.isoformat(),
        week_end_date=s.week_end_date.isoformat(), session_count=s.session_count,
        dominant_theme=s.dominant_theme, week_narrative=s.week_narrative, standout=s.standout,
        new_topics=s.new_topics, goals_moved=s.goals_moved, compared=s.compared)


@router.get("/summaries", response_model=list[LongitudinalSummaryOut])
def weeks(limit: int = 10, state=Depends(get_state)):
    return [_week(s) for s in state.longitudinal.summaries(period="weekly", limit=limit)]


@router.get("/latest", response_model=LongitudinalSummaryOut)
def latest_week(state=Depends(get_state)):
    latest = state.longitudinal.latest("weekly")
    if latest is None:
        raise HTTPException(status_code=404, detail="no week written yet")
    return _week(latest)


@router.get("/chapters", response_model=list[ChapterOut])
def chapters(state=Depends(get_state)):
    """Newest first."""
    arc = state.longitudinal.load_narrative_arc()
    return [ChapterOut(chapter_id=c.chapter_id, title=c.title, start_date=c.start_date.isoformat(),
                       end_date=c.end_date.isoformat() if c.end_date else None, is_current=c.is_current,
                       narrative=c.narrative_summary, growth=c.growth_observed, theme=c.primary_theme,
                       moments=[MomentOut(date=x.date.isoformat(), title=x.title) for x in c.defining_moments])
            for c in reversed(arc.chapters if arc else [])]


@router.get("/lookbacks", response_model=list[LookBackOut])
def look_backs(state=Depends(get_state)):
    """The anniversaries and milestones, newest first, after any whole years."""
    years = [LookBackOut(packet_id=f"year-{y.year}", kind="year_in_review", headline=f"Our year, {y.year}",
                         narrative=y.year_narrative) for y in state.longitudinal.years() if y.year_narrative]
    return years + [LookBackOut(
        packet_id=p.packet_id, kind=p.retrospective_type, headline=p.headline, narrative=p.narrative_reflection,
        questions=p.reflection_questions, reference_date=p.reference_date.isoformat() if p.reference_date else None)
        for p in state.longitudinal.look_backs()]
