"""Layer 5 SC-3: what keeps happening between the user and the people in their life."""
from __future__ import annotations

from datetime import UTC, datetime

from backend.layer5_relationship import detect_patterns

_HISTORY = ("pattern_id", "has_been_surfaced", "surface_count", "user_acknowledged", "last_activation")


def _identity(pattern) -> tuple:
    return pattern.pattern_type, tuple(sorted(pattern.person_ids_involved))


def run(app) -> dict:
    uid = app.default_user_id
    graph = app.people.load_graph(uid)
    if graph is None:
        return {"people": 0, "patterns": 0}
    found = detect_patterns(graph, app.people.recent_events(uid), now=datetime.now(UTC))
    before = {_identity(p): p for p in app.people.active_patterns(uid)}
    for pattern in found:
        earlier = before.pop(_identity(pattern), None)
        if earlier is not None:                       # same pattern, so it keeps what was said about it
            for name in _HISTORY:
                setattr(pattern, name, getattr(earlier, name))
    for gone in before.values():
        gone.is_active = False
    app.people.save_patterns(uid, [*found, *before.values()])
    return {"people": len(graph.nodes), "patterns": len(found)}
