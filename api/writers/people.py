"""Layer 5 on the live path: the people the user talks about."""
from __future__ import annotations

import re

from backend.layer5_relationship import (
    create_node,
    extract_events,
    infer_relationship_from_context,
    is_tentative_match,
    resolve_entity,
)
from backend.layer5_relationship.schemas import PersonNote, RelationshipType, SocialGraph

_TYPE = {
    "family": RelationshipType.FAMILY_IMMEDIATE, "partner": RelationshipType.ROMANTIC_PARTNER,
    "ex": RelationshipType.EX, "close friend": RelationshipType.CLOSE_FRIEND,
    "friend": RelationshipType.FRIEND, "classmate": RelationshipType.PEER_ACADEMIC,
    "colleague": RelationshipType.COLLEAGUE, "manager": RelationshipType.MANAGER,
    "teacher": RelationshipType.AUTHORITY_FIGURE, "mentor": RelationshipType.MENTOR,
}
# How a person can be named by role alone, and the word to show next to their name.
_ROLE = re.compile(r"\b(mother|mom|mum|amma|father|dad|papa|appa|sister|brother|cousin|aunt|uncle|"
                   r"grandmother|grandfather|dadi|dada|nani|nana|ajji|wife|husband|girlfriend|boyfriend|"
                   r"son|daughter|roommate|lab partner|boss|manager|professor|dog|cat|pet)\b", re.IGNORECASE)
_ROLE_NAME = re.compile(rf"^(my |the )?{_ROLE.pattern}$", re.IGNORECASE)
_VALENCE_STEP = 0.25
_NOTES_KEPT = 5


def _role(person: dict, message: str) -> str:
    """"sister" for Priya, from "my sister Priya" or from what the note says about her."""
    name = re.escape(person["name"])
    near = re.search(rf"\bmy (?:\w+ )?{_ROLE.pattern},? {name}\b", message, re.IGNORECASE) \
        or re.search(rf"\b{name}(?:,| is)? my (?:\w+ )?{_ROLE.pattern}", message, re.IGNORECASE) \
        or _ROLE.search(person["note"]) or _ROLE.search(person["name"])
    return near.group(1).lower() if near else ("pet" if person["relationship"] == "pet" else "")


def _find(graph, person: dict, role: str, message: str):
    person_id, confidence = resolve_entity(person["name"], message, list(graph.nodes.values()))
    if person_id is not None and not is_tentative_match(confidence):
        return graph.nodes[person_id]
    # "my sister" and "Priya" are one person once we learn Priya is the sister, whichever came first.
    for node in graph.nodes.values():
        named_by_role = bool(_ROLE_NAME.match(node.display_name)) or bool(_ROLE_NAME.match(person["name"]))
        if role and node.relationship_subtype == role and named_by_role:
            return node
    return None


def note_people(app, ctx, people: list[dict]) -> None:
    if not people:
        return
    graph = app.people.load_graph(ctx.user_id) or SocialGraph(user_id=ctx.user_id)
    touched = {}
    for person in people:
        role = _role(person, ctx.message)
        kind = _TYPE.get(person["relationship"])
        relation = kind.value if kind else infer_relationship_from_context(person["name"], ctx.message)
        node = _find(graph, person, role, ctx.message)
        if node is None:
            node = create_node(person["name"], now=ctx.now)
            graph.nodes[node.person_id] = node
        elif node.person_id not in touched:
            node.mention_count += 1
            node.last_mentioned = ctx.now
        if _ROLE_NAME.match(node.display_name) and not _ROLE_NAME.match(person["name"]):
            node.display_name = person["name"]
        if person["name"].lower() not in (a.lower() for a in node.name_aliases):
            node.name_aliases.append(person["name"])
        if relation:
            node.relationship_type = relation
        node.relationship_subtype = role or node.relationship_subtype
        if person["note"] and person["note"] not in (n.text for n in node.notes):
            node.notes = [*node.notes, PersonNote(person["note"], ctx.user_message_id or "")][-_NOTES_KEPT:]
        if ctx.user_message_id:
            node.source_message_ids.append(ctx.user_message_id)
        touched[node.person_id] = node

    if len(touched) == 1:          # with two people in a message, whose the feeling is would be a guess
        (person_id, node), = touched.items()
        valence = ctx.emotion_intent.primary_emotion.valence
        node.relationship_valence += _VALENCE_STEP * (valence - node.relationship_valence)
        for event in extract_events(ctx.message, session_id=ctx.session_id, person_id=person_id, now=ctx.now):
            event.source_message_id = ctx.user_message_id or ""
            app.people.save_event(ctx.user_id, event)
    graph.version += 1
    graph.last_updated = ctx.now
    app.people.save_graph(graph)
