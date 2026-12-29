"""Goals: what they said they want, and how it is going."""

from __future__ import annotations

from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException

from api.clock import iso
from api.dependencies import get_state
from api.schemas import GoalCreate, GoalOut, GoalUpdate, HabitOut, MilestoneOut
from backend.layer7_goals import OPEN, Goal, GoalStatus, NoteKind, reach_milestone

router = APIRouter(prefix="/goals", tags=["goals"])

_STATUSES = {s.value for s in GoalStatus}
_LISTS = {"": OPEN, "set_aside": (GoalStatus.PAUSED.value, GoalStatus.ABANDONED.value)}


def _out(g) -> GoalOut:
    return GoalOut(
        goal_id=str(g.goal_id),
        title=g.title,
        status=g.status,
        progress_score=g.progress_score,
        description=g.description or "",
        deadline=iso(g.deadline),
        deadline_description=g.deadline_description,
        milestones=[
            MilestoneOut(
                milestone_id=str(m.milestone_id),
                title=m.title or m.description,
                target_date=iso(m.target_date),
                status=m.status,
                reached_at=iso(m.reached_at),
            )
            for m in g.milestones
        ],
        habits=[
            HabitOut(
                title=h.title,
                frequency=h.frequency,
                times=h.target_count_per_period,
                current_streak=h.current_streak,
                best_streak=h.best_streak,
                total_check_ins=h.total_check_ins,
            )
            for h in g.habits
        ],
        why=g.noted(NoteKind.WHY),
        in_the_way=g.noted(NoteKind.IN_THE_WAY),
        helps=g.noted(NoteKind.HELPS),
        measure=g.metric_description,
    )


def _found(state, goal_id: str) -> Goal:
    goal = state.goals.get(goal_id)
    if goal is None:
        raise HTTPException(status_code=404, detail="goal not found")
    return goal


@router.get("", response_model=list[GoalOut])
def list_goals(status: str = "", state=Depends(get_state)):
    """``status``: one status, ``set_aside`` for what they or time let go of, or nothing for what is under way."""
    return [_out(g) for g in state.goals.load_by_status(_LISTS.get(status, (status,)))]


@router.get("/{goal_id}", response_model=GoalOut)
def get_goal(goal_id: str, state=Depends(get_state)):
    return _out(_found(state, goal_id))


@router.post("", response_model=GoalOut, status_code=201)
def create_goal(body: GoalCreate, state=Depends(get_state)):
    if not body.title.strip():
        raise HTTPException(status_code=422, detail="title must not be empty")
    now = datetime.now(UTC)
    goal = Goal(
        title=body.title.strip(),
        description=body.description,
        status=GoalStatus.ACTIVE.value,
        created_at=now,
        last_mentioned_at=now,
        status_changed_at=now,
    )
    state.goals.save(goal)
    return _out(goal)


@router.patch("/{goal_id}", response_model=GoalOut)
def update_goal(goal_id: str, body: GoalUpdate, state=Depends(get_state)):
    goal = _found(state, goal_id)
    if body.status is not None and body.status != goal.status:
        if body.status not in _STATUSES:
            raise HTTPException(status_code=422, detail="invalid status")
        goal.status, goal.status_changed_at = body.status, datetime.now(UTC)
    if body.progress_score is not None:
        goal.progress_score = max(0.0, min(1.0, body.progress_score))
    state.goals.save(goal)
    return _out(goal)


@router.post("/{goal_id}/milestones/{milestone_id}/reached", response_model=GoalOut)
def tick_off(goal_id: str, milestone_id: str, state=Depends(get_state)):
    goal = _found(state, goal_id)
    if not reach_milestone(goal, milestone_id, datetime.now(UTC)):
        raise HTTPException(status_code=404, detail="milestone not found")
    state.goals.save(goal)
    return _out(goal)


@router.delete("/{goal_id}", status_code=204)
def delete_goal(goal_id: str, state=Depends(get_state)):
    if not state.goals.delete(goal_id):
        raise HTTPException(status_code=404, detail="goal not found")
