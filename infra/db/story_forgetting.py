"""Taking a forgotten memory out of the longer story (Layer 10)."""
from __future__ import annotations

import infra.db.models as m
from infra.db.engine import session_scope

WEEK_REDACTED = "I took something out of this week because you asked me to."


def forget_backing(session_factory, store, user_id, memory_ids: set[str]) -> int:
    """A look back built on one of these memories goes; a week or a chapter that used one loses its
    words, and the chapter job writes them again without it."""
    touched = 0
    with session_scope(session_factory) as s:
        for row in s.query(m.Retrospective).filter_by(user_id=str(user_id)):
            if memory_ids & {str(i) for i in row.payload.get("backing_episode_ids") or []}:
                s.delete(row)
                touched += 1
    for week in store.summaries(period="weekly"):
        moment = week.most_emotionally_significant_moment
        if moment is not None and memory_ids & {str(i) for i in moment.episode_ids}:
            week.most_emotionally_significant_moment, week.standout_observation = None, None
            week.week_narrative, week.primary_topics, week.dominant_theme = WEEK_REDACTED, [], ""
            store.save_summary(week)
            touched += 1
    arc = store.load_narrative_arc()
    for chapter in arc.chapters if arc else []:
        kept = [x for x in chapter.defining_moments if not memory_ids & {str(i) for i in x.episode_ids}]
        if len(kept) != len(chapter.defining_moments):
            chapter.defining_moments, chapter.narrative_summary = kept, ""
            touched += 1
    if arc and touched:
        store.save_narrative_arc(arc)
    return touched
