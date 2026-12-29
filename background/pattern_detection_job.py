"""Layer 10: what keeps coming round for them. One already known is not discovered again."""
from __future__ import annotations

from datetime import UTC, datetime, timedelta

from api.records import emotional_records, episodic_records
from backend.layer6_proactivity import on_pattern
from backend.layer10_longitudinal import find_rhythms

_WINDOW = timedelta(days=180)


def run(app) -> dict:
    now = datetime.now(UTC)
    found = find_rhythms(emotional_records(app, now - _WINDOW), episodic_records(app, now - _WINDOW))
    before = {(p.pattern_type, p.about): p for p in app.longitudinal.active_patterns()}
    new = 0
    for pattern in found:
        earlier = before.pop((pattern.pattern_type, pattern.about), None)
        if earlier is not None:
            pattern.pattern_id = earlier.pattern_id
            continue
        new += 1
        app.queue.propose(on_pattern(pattern.pattern_id, pattern.description, now))
    app.longitudinal.save_patterns(found)
    app.longitudinal.deactivate_patterns([p.pattern_id for p in before.values()])
    return {"patterns": len(found), "new_patterns": new}
