"""The live pipeline: every orchestrator step bound to the running app."""
from __future__ import annotations

from functools import partial

from api.steps import crisis, delivering, listening, onboarding, remembering, replying, tools
from backend.pipeline import PipelineSteps


def build_steps(app, state_update) -> PipelineSteps:
    return PipelineSteps(
        safety_scan=partial(crisis.scan, app), perceive=partial(listening.perceive, app),
        classify=partial(listening.classify, app), confirm_crisis=partial(crisis.confirm, app),
        escalate=partial(crisis.escalate, app), recall=partial(remembering.recall, app),
        cold_start=partial(onboarding.overlay, app), tool_use=partial(tools.use, app),
        respond=partial(replying.respond, app), guardrails=delivering.guardrails,
        deliver=partial(delivering.deliver, app), state_update=state_update,
        await_prior_turn=app.post_turn.drain)
