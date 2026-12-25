"""Layer 10 SC-3: recurring patterns in when and how they talk. A pattern keeps its identity from week
to week, so one already mentioned is not discovered again."""
from __future__ import annotations

from datetime import UTC, datetime, timedelta

from api.records import emotional_records, episodic_records, session_records
from backend.layer6_proactivity import on_behavioral_pattern
from backend.layer10_longitudinal.progress_tracker import detect_behavioral_patterns

_WINDOW = timedelta(days=90)


def _identity(pattern) -> tuple[str, str]:
    """The description without the numbers that drift from week to week."""
    return pattern.pattern_type, pattern.description.split(" (")[0].split(" — ")[0]


def run(app) -> dict:
    since = datetime.now(UTC) - _WINDOW
    found = detect_behavioral_patterns(emotional_records(app, since), session_records(app, since),
                                       episodic_records(app, since))
    before = {_identity(p): p for p in app.longitudinal.active_patterns()}
    new = []
    for pattern in found:
        earlier = before.pop(_identity(pattern), None)
        if earlier is None:
            new.append(pattern)
        else:
            pattern.pattern_id = earlier.pattern_id
    app.longitudinal.save_patterns(found)
    app.longitudinal.deactivate_patterns([p.pattern_id for p in before.values()])
    for pattern in new:
        item = on_behavioral_pattern(pattern)
        item.item_id = f"pattern-{pattern.pattern_id}"
        app.queue.propose(item)
    return {"patterns": len(found), "new_patterns": len(new)}
