"""Layer 13 on the live path: while they are new, at most one getting-to-know-you question a sitting."""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Optional

from backend.layer2_memory.keeper_checks import introduces_themself
from backend.layer7_goals import OPEN, GoalStatus
from backend.layer13_onboarding import has_settled_in, next_question

_TENDER_VALENCE = -0.2
_WHAT_THEY_DO = re.compile(r"\b(stud(y|ies|ent)|college|university|school|works?|job|engineer|teach\w*|business)\b", re.I)


@dataclass
class ColdStart:
    question: Optional[str] = None


def _known(app, ctx) -> set[str]:
    uwm = app.memories.load_uwm(ctx.user_id)
    facts = " ".join(f.statement for f in app.memories.active_semantic(ctx.user_id))
    known = set()
    # On a slow computer the notes on the message before this one may still be on their way.
    before = [r["content"] for r in app.messages.history(limit=2) if r["role"] == "user"]
    if any(map(introduces_themself, [ctx.message, *before])) or (uwm and uwm.profile.preferred_name):
        known.add("name")
    if _WHAT_THEY_DO.search(facts):
        known.add("life")
    if app.goals.load_by_status([*OPEN, GoalStatus.PAUSED.value]):
        known.add("goal")
    return known


def overlay(app, ctx) -> Optional[ColdStart]:
    """None once they have settled in."""
    state = app.onboarding.state()
    if not state["cold_start_active"]:
        return None
    if (ctx.emotion_intent.primary_emotion.valence < _TENDER_VALENCE or ctx.emotion_intent.intent.needs_advice
            or ctx.session_id in state["asked_in"]):
        return ColdStart()
    question = next_question(ctx.message, state["session_index"] + 1, {*state["asked"], *_known(app, ctx)})
    if question is None:
        return ColdStart()
    ctx.surfaced.append(lambda: app.onboarding.record_question(ctx.session_id, question.about))
    return ColdStart(question=question.ask)


def settle_in(app, ctx) -> None:
    """After the turn: count the sitting, and stop treating them as new once Nova knows the basics."""
    app.onboarding.record_turn(ctx.session_id or "default")
    state = app.onboarding.state()
    uwm = app.memories.load_uwm(ctx.user_id)
    if state["cold_start_active"] and has_settled_in(
            state["session_index"], app.setting("onboarding", "graduation_sessions", 5),
            bool(uwm and uwm.profile.preferred_name), len(app.memories.active_semantic(ctx.user_id))):
        app.onboarding.settle()
