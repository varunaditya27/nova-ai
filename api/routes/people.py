"""The people in their life, as the user has described them. Editable, because Nova can mishear."""
from __future__ import annotations

from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException

from api.clock import iso
from api.dependencies import get_state
from api.forgetting import forget_person
from api.schemas import ForgottenOut, PersonDetailOut, PersonEdit, PersonOut, SocialEventOut, SocialPatternOut
from backend.layer5_relationship import how_often, standing
from backend.layer5_relationship.schemas import RelationshipType

router = APIRouter(prefix="/people", tags=["people"])

_TYPES = {t.value for t in RelationshipType}


def _person(state, node) -> PersonOut:
    now = datetime.now(UTC)
    stands = standing([e for e in state.people.recent_events(state.default_user_id) if e.person_id == node.person_id], now)
    return PersonOut(
        person_id=node.person_id, display_name=node.display_name, relationship_type=node.relationship_type,
        role=node.relationship_subtype, notes=[n.text for n in node.notes], relationship_valence=node.relationship_valence,
        valence_trend=node.valence_trend, interaction_frequency=how_often(node, now),
        is_support_source=stands.supports_them, active_conflict=stands.open_conflict is not None,
        mention_count=node.mention_count, first_mentioned=iso(node.first_mentioned), last_mentioned=iso(node.last_mentioned))


def _found(state, person_id: str):
    graph = state.people.load_graph(state.default_user_id)
    node = graph.nodes.get(person_id) if graph else None
    if node is None:
        raise HTTPException(status_code=404, detail="person not found")
    return graph, node


@router.get("", response_model=list[PersonOut])
def everyone(state=Depends(get_state)):
    graph = state.people.load_graph(state.default_user_id)
    nodes = sorted(graph.nodes.values(), key=lambda n: n.mention_count, reverse=True) if graph else []
    return [_person(state, n) for n in nodes]


@router.get("/{person_id}", response_model=PersonDetailOut)
def one(person_id: str, state=Depends(get_state)):
    uid = state.default_user_id
    _, node = _found(state, person_id)
    return PersonDetailOut(
        **_person(state, node).model_dump(),
        recent_events=[SocialEventOut(
            event_id=e.event_id, event_type=e.event_type, summary=e.summary, event_valence=e.event_valence,
            event_timestamp=iso(e.reported_timestamp), is_resolved=e.is_resolved)
            for e in state.people.recent_events(uid) if e.person_id == person_id],
        active_patterns=[SocialPatternOut(
            pattern_id=p.pattern_id, pattern_type=p.pattern_type,
            plain_language_description=p.plain_language_description, pattern_confidence=p.pattern_confidence,
            is_active=p.is_active) for p in state.people.active_patterns(uid) if person_id in p.person_ids_involved])


@router.patch("/{person_id}", response_model=PersonOut)
def put_right(person_id: str, body: PersonEdit, state=Depends(get_state)):
    graph, node = _found(state, person_id)
    if body.relationship_type is not None:
        if body.relationship_type not in _TYPES:
            raise HTTPException(status_code=422, detail="unknown kind of relationship")
        node.relationship_type = body.relationship_type
    if body.display_name and body.display_name.strip():
        node.display_name = body.display_name.strip()[:60]
        if node.display_name.lower() not in (a.lower() for a in node.name_aliases):
            node.name_aliases.append(node.display_name)
    if body.role is not None:
        node.relationship_subtype = body.role.strip()[:40] or None
    state.people.save_graph(graph)
    return _person(state, node)


@router.delete("/{person_id}", response_model=ForgottenOut)
def forget(person_id: str, and_messages: bool = False, state=Depends(get_state)):
    receipt = forget_person(state, person_id, and_messages=and_messages)
    if receipt is None:
        raise HTTPException(status_code=404, detail="person not found")
    return ForgottenOut(receipt=receipt)
