"""Layer 5 — Relationships: the people in their life.

``people`` who someone is and how things stand, ``events`` what happened between them, ``patterns`` what keeps happening,
``noticing`` whether now is the moment to say so. Built only from what the user has said, never guessed at."""

from backend.layer5_relationship.events import detect, extract_events
from backend.layer5_relationship.noticing import something_noticed
from backend.layer5_relationship.patterns import detect_patterns
from backend.layer5_relationship.people import (
    courtesy_title,
    feel_about,
    how_often,
    mention,
    relationship_named,
    settles,
    standing,
)

__all__ = [
    "courtesy_title", "detect",
    "detect_patterns",
    "extract_events",
    "feel_about",
    "how_often",
    "mention",
    "relationship_named",
    "settles",
    "something_noticed",
    "standing",
]
