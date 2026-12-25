"""The Today page, the calendar of days, and the firsts: views over what other layers keep."""
from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException

from api.clock import as_utc
from api.dependencies import get_state
from api.outreach import waiting
from api.schemas import CalendarOut, HomeOut, MuseumEntryOut, MuseumOut
from api.steps.replying import display_name
from backend.layer7_goals.schemas import GoalStatus

router = APIRouter(tags=["continuity"])

_ACTIVE = [GoalStatus.ACTIVE.value, GoalStatus.ON_TRACK.value, GoalStatus.AT_RISK.value]
_GREETING = {"morning": "Good morning", "early_morning": "Good morning", "afternoon": "Good afternoon"}


def _weather(last: Optional[datetime], now: datetime) -> str:
    """How long it has been, as weather."""
    if last is None:
        return "clear"
    days = (now - as_utc(last)).total_seconds() / 86400.0
    return "sunny" if days < 1 else "clear" if days < 4 else "cloudy" if days < 10 else "distant"


def _iso(moment):
    return moment.isoformat() if moment is not None else None


@router.get("/home", response_model=HomeOut)
def home(state=Depends(get_state)):
    now = datetime.now(UTC)
    arc = state.longitudinal.load_narrative_arc()
    chapter = arc.current_chapter if arc is not None else None
    last = state.messages.last_from("user")
    said_first = waiting(state)
    return HomeOut(
        greeting=_GREETING.get(state.clock.band(now), "Good evening"), current_chapter=chapter.title if chapter else None,
        relationship_stage=state.relationship.load().stage, last_interaction_at=_iso(last),
        weather=_weather(last, now), active_goals=len(state.goals.load_by_status(_ACTIVE)),
        top_proactive=said_first[1]["content"][:200] if said_first else None,
        cold_start_active=state.onboarding.state()["cold_start_active"], message_count=state.messages.count(),
        name=display_name(state) or None)


@router.get("/calendar", response_model=CalendarOut)
def calendar(start: Optional[str] = None, end: Optional[str] = None, state=Depends(get_state)):
    """Messages per local day."""
    now = datetime.now(UTC)
    try:
        since = datetime.fromisoformat(start) if start else now - timedelta(days=31)
        until = datetime.fromisoformat(end) if end else now
    except ValueError:
        raise HTTPException(status_code=422, detail="invalid start/end datetime")
    return CalendarOut(start=_iso(since), end=_iso(until),
                       days=state.messages.day_activity(since, until, state.clock.zone))


@router.get("/museum", response_model=MuseumOut)
def museum(state=Depends(get_state)):
    entries = []

    def add(label: str, content: str, when) -> None:
        entries.append(MuseumEntryOut(label=label, content=content[:200], when=_iso(when)))

    first = state.messages.first()
    if first is not None:
        add("First conversation", first["content"], first["created_at"])
    milestones = state.messages.list_milestones()
    if milestones:
        add("First milestone", milestones[0]["milestone_label"] or milestones[0]["content"], milestones[0]["created_at"])
    goals = sorted((g for g in state.goals.load_by_status([s.value for s in GoalStatus]) if g.created_at),
                   key=lambda g: g.created_at)
    if goals:
        add("First goal", goals[0].title, goals[0].created_at)
    return MuseumOut(entries=entries)
