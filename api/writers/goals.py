"""Layer 7 after the reply: a goal they state, what they say about one they have, and when to ask about it."""
from __future__ import annotations

from datetime import datetime

from backend.layer2_memory.keeper_checks import worth_reading
from backend.layer6_proactivity import on_goal_date
from backend.layer7_goals import (
    OPEN,
    Goal,
    GoalEventType,
    GoalStatus,
    check_in,
    gives_up,
    might_be_about_a_goal,
    pause,
    plan,
    read_goal,
    record,
    take_in,
)

ABOUT_IT = 0.5                       # how close a message is to a goal's title when it is about that goal
_SAME_GOAL = 0.82
_KNOWN = [*OPEN, GoalStatus.PAUSED.value]


def _habits(app, ctx, goals: list[Goal], now: datetime) -> None:
    for goal in goals:
        if goal.status in OPEN and check_in(goal, ctx.message, ctx.user_message_id, now, app.embedder.similarity, ABOUT_IT):
            app.goals.save(goal)


def _what_they_said(app, ctx, goals: list[Goal], now: datetime) -> None:
    alike = app.embedder.similarity
    if not worth_reading(ctx.message) or not might_be_about_a_goal(ctx.message, goals, alike):
        return
    heard = read_goal(ctx.message, goals, now, alike, _SAME_GOAL, app.read_json)
    if heard is None or app.messages.get(ctx.user_message_id)["redacted"]:       # forgotten while it was being read
        return
    goal = heard.goal or Goal(title=heard.title, raw_statement=ctx.message, source_message_id=ctx.user_message_id,
                              created_at=now, status=GoalStatus.ACTIVE.value, status_changed_at=now)
    take_in(goal, heard, ctx.user_message_id, now)
    if heard.goal is not None and heard.progress is not None:
        for_now = heard.progress is GoalEventType.ABANDONED and not gives_up(ctx.message)
        record(goal, GoalEventType.PROGRESS_NEGATIVE if for_now else heard.progress, heard.step_id, ctx.user_message_id, now)
        if for_now:
            pause(goal, now)
    app.goals.save(goal)
    if heard.goal is None:
        goal.milestones, goal.habits = plan(goal, now, app.read_json)
        app.goals.save(goal)


def _ask_when_a_date_is_near(app, now: datetime) -> None:
    for goal in app.goals.load_by_status(OPEN):
        dates = [(m.target_date, m.title) for m in goal.milestones if m.target_date and m.status != "reached"]
        if goal.deadline:
            dates.append((goal.deadline, goal.deadline_description or "the day they set themselves"))
        ahead = min((d for d in dates if d[0] >= now), default=None)
        if ahead is not None:
            app.queue.propose(on_goal_date(goal.goal_id, goal.title, ahead[1], ahead[0], now))


def follow(app, ctx) -> None:
    now = app.clock.local(ctx.now)               # a habit's day is their day, not UTC's
    goals = app.goals.load_by_status(_KNOWN)
    _habits(app, ctx, goals, now)
    _what_they_said(app, ctx, goals, now)
    if not app.onboarding.state()["cold_start_active"]:        # Nova doesn't write first to someone new
        _ask_when_a_date_is_near(app, now)
