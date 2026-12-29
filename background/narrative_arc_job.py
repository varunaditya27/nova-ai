"""Layer 10: rebuild the chapters and write the one they are living in. Closed chapters keep the words they closed with,
until a memory in them is forgotten."""
from __future__ import annotations

from datetime import date, timedelta

from api.records import began_on, emotional_records, episodic_records, goals_moved, narrator
from backend.layer7_goals import OPEN
from backend.layer10_longitudinal import build_arc, write_chapter

_WORDS = ("chapter_id", "title", "primary_theme", "narrative_summary", "growth_observed", "defining_moments",
          "backing_episode_ids")


def run(app) -> dict:
    began = began_on(app)
    if began is None:
        return {"chapters": 0}
    episodes, moods, events = episodic_records(app), emotional_records(app), app.longitudinal.life_events()
    written = app.longitudinal.load_narrative_arc()
    before = {c.start_date: c for c in written.chapters} if written else {}
    arc = build_arc(app.default_user_id, began, events)
    for chapter in arc.chapters:
        earlier = before.get(chapter.start_date)
        for name in _WORDS if earlier is not None else ():
            setattr(chapter, name, getattr(earlier, name))
        just_closed = earlier is not None and earlier.is_current and not chapter.is_current
        if not (chapter.is_current or just_closed or not chapter.narrative_summary):
            continue
        last = chapter.end_date - timedelta(days=1) if chapter.end_date else date.max
        within = [r for r in episodes if chapter.start_date <= r.date <= last]
        goals = goals_moved(app, chapter.start_date, last)
        if chapter.is_current:
            goals += [f"Goal: {g.title}" for g in app.goals.load_by_status(OPEN)]
        write_chapter(chapter, episodes=within, moods=[m for m in moods if chapter.start_date <= m.date <= last],
                      events=[e for e in events if e.event_id in chapter.life_events], goals=goals, narrate_fn=narrator(app))
    app.longitudinal.save_narrative_arc(arc)
    return {"chapters": len(arc.chapters), "life_events": len(events)}
