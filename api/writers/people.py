"""Layer 5 on the live path: the people the user talks about."""
from __future__ import annotations

import re

from backend.layer5_relationship import (
    courtesy_title,
    detect,
    extract_events,
    feel_about,
    mention,
    relationship_named,
    settles,
)
from backend.layer5_relationship.schemas import PersonNote, RelationshipType, SocialGraph, SocialNode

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
_COMPARED = re.compile(rf"\b(?:like|as|her|his)(?: an?)? {_ROLE.pattern}", re.IGNORECASE)   # "acts like her mother"
_NOTES_KEPT = 5
_STRANGER = re.compile(r"\b(patient|customer|client|stranger)\b", re.IGNORECASE)
_CORRECTED = re.compile(r"\b(?:name is|it's|its) (\w+),? not (\w+)", re.IGNORECASE)    # "her name is Asha not Isha"
_LOOSE = ("friend", "acquaintance", "")     # what the model says when it was not told; never over what they did say


def _role(person: dict, message: str) -> str:
    """"sister" for Priya, from "my sister Priya" or from what the note says about her."""
    name = re.escape(person["name"])
    near = re.search(rf"\bmy (?:\w+ )?{_ROLE.pattern},? {name}\b", message, re.IGNORECASE) \
        or re.search(rf"\b{name}(?:,| is)? my (?:\w+ )?{_ROLE.pattern}", message, re.IGNORECASE) \
        or _ROLE.search(_COMPARED.sub("", person["note"])) \
        or (not courtesy_title(person["name"]) and _ROLE.search(person["name"]))
    return near.group(1).lower() if near else ("pet" if person["relationship"] == "pet" else "")


def _find(graph, person: dict, role: str):
    said = person["name"].lower().strip()
    for node in graph.nodes.values():
        if said in (a.lower() for a in [node.display_name, *node.name_aliases]):
            return node
    # "my sister" and "Priya" are one person once we learn Priya is the sister, whichever came first.
    for node in graph.nodes.values():
        named_by_role = bool(_ROLE_NAME.match(node.display_name)) or bool(_ROLE_NAME.match(person["name"]))
        if role and node.relationship_subtype == role and named_by_role:
            return node
    return None


def _describe(node, person: dict, role: str, message: str, message_id: str) -> None:
    if _ROLE_NAME.match(node.display_name) and not _ROLE_NAME.match(person["name"]):
        node.display_name = person["name"]
    if person["name"].lower() not in (a.lower() for a in node.name_aliases):
        node.name_aliases.append(person["name"])
    # What they are to each other changes when they say so; an engagement in the story did not make a friend a partner.
    settled = node.relationship_type != "unknown" and not role and person["relationship"] != "ex"
    kind = None if settled or (courtesy_title(person["name"]) and not role) else _TYPE.get(person["relationship"])
    node.relationship_type = (kind.value if kind else relationship_named(person["name"], message)) or node.relationship_type
    node.relationship_subtype = role or node.relationship_subtype
    if person["note"] and person["note"] not in (n.text for n in node.notes):
        node.notes = [*node.notes, PersonNote(person["note"], message_id)][-_NOTES_KEPT:]


def _a_person(name: str, message: str) -> bool:
    """"joined Apollo" and "lost a patient" name a place and a stranger, not somebody in their life."""
    said = re.escape(name)
    # "drunk guy", "old lady": a description in lower case, not somebody they know by it.
    if _STRANGER.search(name) or re.fullmatch(r"(?:\w+ )+(?:guy|man|woman|lady|person|kid)", name) and name in message:
        return False
    return bool(_ROLE.search(name)) or not re.search(
        rf"\b(?:quit|joined|left|at) {said}\b|\b(?:a|an) (?:\w+ )?{said}\b", message, re.IGNORECASE)


def _renamed(graph, message: str) -> bool:
    fixed = _CORRECTED.search(message.replace("\u2019", "'"))
    if not fixed:
        return False
    right, wrong = fixed[1], fixed[2]
    for node in graph.nodes.values():
        if node.display_name.lower() == wrong.lower():
            node.display_name = right
            node.name_aliases = [a for a in node.name_aliases if a.lower() != wrong.lower()] + [right]
            return True
    return False


def note_people(app, ctx, people: list[dict]) -> None:
    mine = app.their_name().lower()
    people = [p for p in people if p["name"].lower() != mine and _a_person(p["name"], ctx.message)]
    graph = app.people.load_graph(ctx.user_id) or SocialGraph(user_id=ctx.user_id)
    if not people and detect(ctx.message):      # "Kavya and i made up": known already, and the note-taker listed nobody
        people = [{"name": n.display_name, "note": "", "relationship": ""} for n in graph.nodes.values()
                  if re.search(rf"\b{re.escape(n.display_name)}\b", ctx.message, re.IGNORECASE)]
    if not _renamed(graph, ctx.message) and not people:
        return
    touched = {}
    for person in people:
        role = _role(person, ctx.message)
        node = _find(graph, person, role)
        if node is None:
            node = SocialNode(display_name=person["name"])
            graph.nodes[node.person_id] = node
        if node.person_id not in touched:
            mention(node, ctx.now)
            node.source_message_ids.append(ctx.user_message_id)
        _describe(node, person, role, ctx.message, ctx.user_message_id)
        touched[node.person_id] = person["note"]

    if len(touched) == 1:          # with two people in a message, whose the feeling is would be a guess
        (person_id, note), = touched.items()
        emotion = ctx.emotion_intent.primary_emotion
        feel_about(graph.nodes[person_id], emotion.valence)
        for event in extract_events(ctx.message, person_id=person_id, note=note, intensity=emotion.intensity, now=ctx.now,
                                    source_message_id=ctx.user_message_id):
            if settles(event):
                app.people.settle(ctx.user_id, person_id)
            app.people.save_event(ctx.user_id, event)
    app.people.save_graph(graph)
