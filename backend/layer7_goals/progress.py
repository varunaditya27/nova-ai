"""How a goal is going, read from ordinary talk. They never have to report anything."""

from __future__ import annotations

import re
from collections.abc import Callable, Iterable, Sequence
from datetime import datetime, timedelta
from typing import Optional

from backend.layer7_goals.reader import Heard
from backend.layer7_goals.schemas import (
    OPEN,
    Goal,
    GoalEvent,
    GoalEventType,
    GoalNote,
    GoalStatus,
    Habit,
    Milestone,
    NoteKind,
)

_Kind = GoalEventType
_DONE = re.compile(
    r"\b(completed it|achieved|got there|hit my goal|crossed the finish line|(finally|i) did it|reached my goal"
    r"|finished it|i (finally )?(finished|completed))\b",
    re.I,
)
_LET_GO = re.compile(
    r"\b(giv(?:e|ing) up|gave up|dropping (?:it|the|my)|i'?m done with|decided not to|changed my mind about"
    r"|not doing that anymore|not realistic|not the right time)\b",
    re.I,
)
_BETTER = re.compile(
    r"\b(did it|completed|finished|made it|went ahead|actually did|kept at it|stuck to it|back on track|good week"
    r"|progress|getting better|improving|feels easier|didn'?t skip|hit (my|a)|streak|getting closer|cleared|passed)\b",
    re.I,
)
_WORSE = re.compile(
    r"\b(slipped( up)?|messed up|haven'?t|failed( to)?|not doing it|stopped|quit|too hard|can'?t keep up|fell off"
    r"|derailed|(?<!didn't )(?<!didnt )skipped|missed|behind on|totally forgot|been avoiding)\b",
    re.I,
)
_DID_IT = re.compile(
    r"\b(i|we)\s+(just |finally |also |actually )?(went|did|ran|walked|worked out|practi[sc]ed|studied|read|wrote"
    r"|meditated|stretched|cooked|trained|completed|finished|stuck|kept)\b",
    re.I,
)
_STEP, _HABIT_STEP = {_Kind.PROGRESS_POSITIVE: 0.08, _Kind.PROGRESS_NEGATIVE: -0.05}, 0.03
_NOTES_KEPT = 4  # of each kind; the newest say how it is now
_QUIET, _GONE = timedelta(days=14), timedelta(days=30)


def signal(message: str) -> Optional[GoalEventType]:
    text = message.replace("’", "'")
    if _DONE.search(text):
        return _Kind.COMPLETED
    if _LET_GO.search(text):
        return _Kind.ABANDONED
    better, worse = len(_BETTER.findall(text)), len(_WORSE.findall(text))
    return None if better == worse else _Kind.PROGRESS_POSITIVE if better > worse else _Kind.PROGRESS_NEGATIVE


def _status(goal: Goal, status: GoalStatus, now: datetime) -> None:
    if goal.status != status.value:
        goal.status, goal.status_changed_at = status.value, now


def _reach(goal: Goal, milestone: Milestone, now: datetime) -> None:
    milestone.status, milestone.reached_at = "reached", now
    goal.progress_score = min(1.0, goal.progress_score + milestone.progress_weight)


def reach_milestone(goal: Goal, milestone_id: str, now: datetime) -> bool:
    """False if there is no such step. Ticking one twice counts once."""
    step = next((m for m in goal.milestones if m.milestone_id == milestone_id), None)
    if step is not None and step.status != "reached":
        _reach(goal, step, now)
    return step is not None


def record(goal: Goal, heard: GoalEventType, step_id: Optional[str], message_id: str, now: datetime) -> None:
    """Progress, a setback, the finish or letting it go; ``step_id``: a step they have now done."""
    goal.signal_events.append(GoalEvent(heard.value, now, message_id))
    if heard is _Kind.COMPLETED:
        goal.progress_score = 1.0
        _status(goal, GoalStatus.COMPLETED, now)
    elif heard is _Kind.ABANDONED:
        _status(goal, GoalStatus.ABANDONED, now)
    else:
        if step_id is None or not reach_milestone(goal, step_id, now):
            goal.progress_score = max(0.0, min(1.0, goal.progress_score + _STEP[heard]))
        _status(goal, GoalStatus.ON_TRACK if heard is _Kind.PROGRESS_POSITIVE else GoalStatus.ACTIVE, now)


def gives_up(message: str) -> bool:
    """"I've stopped running, my knee's bad" is for now. Only words like these let a goal go."""
    return bool(_LET_GO.search(message.replace("\u2019", "'")))


def pause(goal: Goal, now: datetime) -> None:
    _status(goal, GoalStatus.PAUSED, now)


def take_in(goal: Goal, heard: Heard, message_id: str, now: datetime) -> None:
    """What this message adds to a goal: why, what is in the way, what helps, a new date. Talk of one that had gone quiet
    brings it back."""
    goal.last_mentioned_at = now
    if goal.status in (GoalStatus.PAUSED.value, GoalStatus.AT_RISK.value):
        _status(goal, GoalStatus.ACTIVE, now)
    if heard.deadline is not None:
        goal.deadline, goal.deadline_description = heard.deadline, heard.deadline_words
    goal.metric_description = heard.measure or goal.metric_description
    for kind, text in heard.notes.items():
        if text.lower() not in (t.lower() for t in goal.noted(kind)):
            goal.notes.append(GoalNote(kind.value, text, now, message_id))
    goal.notes = [n for kind in NoteKind for n in [n for n in goal.notes if n.kind == kind.value][-_NOTES_KEPT:]]


def _period(when: datetime, frequency: str) -> int:
    """The day, or the Monday-to-Sunday week for a weekly habit; the next one is one more."""
    day = when.date().toordinal()
    return (day - 1) // 7 if frequency == "weekly" else day


def check_in(
    goal: Goal, message: str, message_id: str, now: datetime, alike: Callable[[str, str], float], close: float
) -> Optional[Habit]:
    """ "I went for a run this morning" keeps the running habit. Once per day or week; ``now`` is their local time."""
    if not _DID_IT.search(message) and signal(message) not in (_Kind.PROGRESS_POSITIVE, _Kind.COMPLETED):
        return None
    habit = max(goal.habits, key=lambda h: alike(message, h.title), default=None)
    if habit is None or alike(message, habit.title) < close:
        return None
    period = _period(now, habit.frequency)
    last = _period(habit.last_checked_in, habit.frequency) if habit.last_checked_in else None
    if last == period:
        return None
    habit.current_streak = habit.current_streak + 1 if last == period - 1 else 1
    habit.best_streak = max(habit.best_streak, habit.current_streak)
    habit.total_check_ins, habit.last_checked_in = habit.total_check_ins + 1, now
    goal.progress_score = min(1.0, goal.progress_score + _HABIT_STEP)
    goal.signal_events.append(GoalEvent(_Kind.HABIT_CHECKED.value, now, message_id))
    goal.last_mentioned_at = now
    return habit


def let_rest(goals: Iterable[Goal], now: datetime) -> list[Goal]:
    """Nobody has mentioned it: at risk, then paused. Only the user lets a goal go. Returns the ones that changed."""
    changed = []
    for goal in goals:
        if goal.last_mentioned_at is None:
            continue
        quiet, before = now - goal.last_mentioned_at, goal.status
        if goal.status == GoalStatus.AT_RISK.value and quiet >= _GONE:
            _status(goal, GoalStatus.PAUSED, now)
        elif goal.status in OPEN[:2] and quiet >= _QUIET:
            _status(goal, GoalStatus.AT_RISK, now)
        if goal.status != before:
            changed.append(goal)
    return changed


def moved(goal: Goal, start: datetime, end: datetime) -> Optional[GoalEventType]:
    """The most telling thing that happened to it between two moments."""
    kinds = {e.event_type for e in goal.signal_events if start <= e.timestamp < end}
    order: Sequence[GoalEventType] = (
        _Kind.COMPLETED,
        _Kind.ABANDONED,
        _Kind.PROGRESS_NEGATIVE,
        _Kind.PROGRESS_POSITIVE,
        _Kind.HABIT_CHECKED,
    )
    return next((k for k in order if k.value in kinds), None)
