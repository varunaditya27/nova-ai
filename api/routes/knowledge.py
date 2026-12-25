"""What Nova knows about them, all of it, and the means to change any of it."""

from __future__ import annotations

from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException

from api.dependencies import get_state
from api.forgetting import correct_fact, forget_fact, forget_situation
from api.routes.memory import fact_out
from api.schemas import (
    BeliefOut,
    EndedOut,
    FactIn,
    ForgottenOut,
    KnowledgeOut,
    NameIn,
    SemanticOut,
    SensitivityOut,
    SituationOut,
)
from api.steps.replying import display_name
from backend.layer2_memory import current_situations, end_situation, new_fact
from backend.layer2_memory.schemas import UserWorldModel

router = APIRouter(prefix="/knowledge", tags=["knowledge"])


def _world(state) -> UserWorldModel:
    return state.memories.load_uwm(state.default_user_id) or UserWorldModel(
        user_id=state.default_user_id, created_at=datetime.now(UTC)
    )


def _belief(b) -> BeliefOut:
    last = b.update_history[-1] if b.update_history else None
    return BeliefOut(
        statement=b.statement,
        used_to_think=last.prior_statement if last else None,
        changed_at=last.updated_at.isoformat() if last else None,
    )


def _belief(b) -> BeliefOut:
    last = b.update_history[-1] if b.update_history else None
    return BeliefOut(
        statement=b.statement,
        used_to_think=last.prior_statement if last else None,
        changed_at=last.updated_at.isoformat() if last else None,
    )


def _words(text: str) -> str:
    text = " ".join(text.split())[:300]
    if not text:
        raise HTTPException(status_code=422, detail="it needs some words")
    return text


@router.get("", response_model=KnowledgeOut)
def everything_known(state=Depends(get_state)):
    world, now = _world(state), datetime.now(UTC)
    psych = world.psychological_model
    facts = sorted(
        state.memories.active_semantic(state.default_user_id),
        reverse=True,
        key=lambda f: f.created_at.isoformat() if f.created_at else "",
    )
    return KnowledgeOut(
        name=display_name(state) or None,
        facts=[fact_out(f) for f in facts],
        ongoing=[
            SituationOut(
                situation_id=str(s.situation_id),
                description=s.description,
                stressful=s.emotional_weight > 0,
                started_at=s.started_at.isoformat() if s.started_at else None,
            )
            for s in current_situations(world, now)
        ],
        helps=[h for h in (psych.preferred_support_style or "").split("; ") if h],
        upsets=[SensitivityOut(trigger_id=str(t.trigger_id), description=t.description) for t in psych.known_triggers],
        noticed=[p.description for p in state.longitudinal.active_patterns()],
        used_to_be=[
            EndedOut(memory_id=str(f.memory_id), statement=f.statement, until=f.ended_at.isoformat())
            for f in sorted(state.memories.ended_semantic(state.default_user_id), key=lambda f: f.ended_at, reverse=True)
        ],
        nova_believes=[_belief(b) for b in state.memories.identity_beliefs() if not b.is_immutable],
    )


@router.put("/name", status_code=204)
def set_name(body: NameIn, state=Depends(get_state)):
    world = _world(state)
    world.profile.preferred_name = _words(body.name)[:60]
    state.memories.save_uwm(world)


@router.post("/facts", response_model=SemanticOut, status_code=201)
def tell(body: FactIn, state=Depends(get_state)):
    text = _words(body.text)
    fact = new_fact(state.default_user_id, text, state.embedder.embed(text), datetime.now(UTC), "")
    fact.confidence = 1.0
    state.memories.save_semantic(fact)
    return fact_out(fact)


@router.put("/facts/{fact_id}", status_code=204)
def reword(fact_id: str, body: FactIn, state=Depends(get_state)):
    if not correct_fact(state, fact_id, _words(body.text)):
        raise HTTPException(status_code=404, detail="fact not found")


@router.delete("/facts/{fact_id}", response_model=ForgottenOut)
def forget(fact_id: str, and_messages: bool = False, state=Depends(get_state)):
    receipt = forget_fact(state, fact_id, and_messages=and_messages)
    if receipt is None:
        raise HTTPException(status_code=404, detail="fact not found")
    return ForgottenOut(receipt=receipt)


@router.post("/ongoing/{situation_id}/over", status_code=204)
def over(situation_id: str, state=Depends(get_state)):
    world = _world(state)
    if not end_situation(world, situation_id, datetime.now(UTC)):
        raise HTTPException(status_code=404, detail="not found")
    state.memories.save_uwm(world)


@router.delete("/ongoing/{situation_id}", response_model=ForgottenOut)
def forget_ongoing(situation_id: str, state=Depends(get_state)):
    receipt = forget_situation(state, situation_id)
    if receipt is None:
        raise HTTPException(status_code=404, detail="not found")
    return ForgottenOut(receipt=receipt)


@router.delete("/upsets/{trigger_id}", status_code=204)
def forget_upset(trigger_id: str, state=Depends(get_state)):
    world = _world(state)
    psych = world.psychological_model
    psych.known_triggers = [t for t in psych.known_triggers if str(t.trigger_id) != trigger_id]
    state.memories.save_uwm(world)


@router.delete("/helps", status_code=204)
def forget_helps(state=Depends(get_state)):
    world = _world(state)
    world.psychological_model.preferred_support_style = None
    state.memories.save_uwm(world)
