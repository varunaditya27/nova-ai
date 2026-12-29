"""Layer 11 SC-4, once a week: this month beside the one before, to see whether Nova is taking the place of people."""
from __future__ import annotations

import re
from datetime import UTC, datetime, timedelta

from backend.layer11_safety import Month, leaning

_MONTH = timedelta(days=28)
_LATE = ("late_night", "early_morning")


def _month(app, names: list[str], start: datetime, end: datetime) -> Month:
    said = " ".join(app.messages.said_between(start, end))
    began = [at for _, at, _ in app.messages.sessions_since(start) if at < end]
    return Month(said=said, sittings=len(began), late_nights=sum(app.clock.band(at) in _LATE for at in began),
                 people=sum(re.search(rf"\b{re.escape(name)}\b", said, re.IGNORECASE) is not None for name in names))


def run(app) -> dict:
    now, graph = datetime.now(UTC), app.people.load_graph(app.default_user_id)
    names = [person.display_name for person in graph.nodes.values()] if graph else []
    tier, signs = leaning(_month(app, names, now - _MONTH, now), _month(app, names, now - 2 * _MONTH, now - _MONTH))
    return {"tier": tier, "signs": signs}
