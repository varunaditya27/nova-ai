"""Layer 10 SC-1: rebuild the chapters and write the one they are living in. Closed chapters keep the
words they closed with."""
from __future__ import annotations

from datetime import UTC, datetime

from api.records import began_on, emotional_records, episodic_records, narrator
from backend.layer7_goals.schemas import GoalStatus
from backend.layer10_longitudinal.life_narrative_engine import synthesize_chapter
from backend.layer10_longitudinal.narrative_arc import build_narrative_arc

_WORDS = ("title", "narrative_summary", "primary_theme", "secondary_themes", "growth_observed", "defining_moments",
          "chapter_id", "synthesis_version", "last_synthesized_at")


def run(app) -> dict:
    began = began_on(app)
    if began is None:
        return {"chapters": 0}
    now = datetime.now(UTC)
    episodes, moods, events = episodic_records(app), emotional_records(app), app.longitudinal.life_events()
    written = app.longitudinal.load_narrative_arc()
    before = {c.start_date: c for c in written.chapters} if written else {}
    arc = build_narrative_arc(app.default_user_id, began, life_events=events, emotional_records=moods,
                              now=app.clock.today(now))
    goals = app.goals.load_by_status([GoalStatus.ACTIVE.value, GoalStatus.ON_TRACK.value])
    for chapter in arc.chapters:
        earlier = before.get(chapter.start_date)
        if earlier is not None:
            for name in _WORDS:
                setattr(chapter, name, getattr(earlier, name))
        if chapter.is_current or not chapter.narrative_summary:
            within = [e for e in episodes if chapter.end_date is None or e.date < chapter.end_date]
            synthesize_chapter(chapter, within, [e for e in events if e.event_id in chapter.life_events],
                               goals if chapter.is_current else [],
                               [m for m in moods if m.date >= chapter.start_date
                                and (chapter.end_date is None or m.date < chapter.end_date)],
                               narrate_fn=narrator(app), now=now)
    arc.narrative_version = (written.narrative_version if written else 0) + 1
    app.longitudinal.save_narrative_arc(arc)
    return {"chapters": len(arc.chapters), "life_events": len(events)}
