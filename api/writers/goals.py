"""Layer 7 on the live path: goals the user states, progress they mention, and when to ask about them."""
from __future__ import annotations

from api.proactive_gen import goal_checkin_item
from backend.layer7_goals import decompose_goal, run_goal_pipeline
from backend.layer7_goals.schemas import GoalStatus

_OPEN = [GoalStatus.ACTIVE.value, GoalStatus.ON_TRACK.value, GoalStatus.AT_RISK.value]


def _read(app):
    return lambda prompt: app.read_json("You extract structured data. Return JSON only.", [], prompt)


def follow(app, ctx) -> None:
    now = app.clock.local(ctx.now)               # a habit's day is their day, not UTC's
    output = run_goal_pipeline(
        ctx.message, goal_store=app.goals, message_id=ctx.user_message_id or "",
        extractor_llm_fn=_read(app), similarity_fn=app.embedder.similarity, now=now)
    for goal_id in output.new_goals_created:
        goal = app.goals.get(goal_id)
        goal.source_message_id = ctx.user_message_id or ""
        goal.milestones, goal.habits = decompose_goal(goal, llm_fn=_read(app), now=now)
        app.goals.update_goal(goal)
    if app.onboarding.state()["cold_start_active"]:
        return                                      # Nova doesn't reach out first to someone new
    for goal in app.goals.load_by_status(_OPEN):
        item = goal_checkin_item(goal, now)
        if item is not None:
            app.queue.propose(item)
