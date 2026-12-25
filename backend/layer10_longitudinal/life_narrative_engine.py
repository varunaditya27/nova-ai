"""SC-1 — Life Narrative Engine: chapter synthesis (architecture doc §3.3).

Synthesizes a chapter's human-readable narrative from grounded evidence. Synthesis is *not*
free-form generation: it extracts defining moments by significance, builds a citation-constrained
prompt, and calls an injected ``llm_fn``. Without a model (or on failure) it falls back to a
**grounded factual** summary built only from the evidence — never invented interpretation
(§13.3: fabricated longitudinal memory is worse than none).
"""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Optional

from backend.layer10_longitudinal.narration import NarrateFn, dated, narrate
from backend.layer10_longitudinal.narrative_arc import compute_emotional_arc
from backend.layer10_longitudinal.schemas import (
    ChapterSynthesis,
    LifeChapter,
    NarrativeMoment,
)

_SIGNIFICANCE_IMPORTANCE = 0.70
_SIGNIFICANCE_INTENSITY = 0.75


def extract_defining_moments(episodic_records: list, threshold: float = _SIGNIFICANCE_IMPORTANCE):
    """Select narrative-worthy episodes by significance (architecture doc §3.3 step 1)."""
    moments = []
    for e in episodic_records:
        if (e.importance_score >= threshold or e.emotional_intensity >= _SIGNIFICANCE_INTENSITY
                or e.is_life_event_anchor):
            moments.append(NarrativeMoment(
                date=e.date, title=e.title or "A moment", episode_ids=[e.episode_id],
                significance_score=max(e.importance_score, e.emotional_intensity)))
    return moments


def _plain_chapter(moments, life_events) -> str:
    """The chapter without a model: its events, named and nothing else (§13.3)."""
    named = [e.title for e in life_events] + [m.title for m in moments]
    if not named:
        return "This chapter is just beginning."
    return "In this chapter: " + "; ".join(t.rstrip(".") for t in dict.fromkeys(named[:6])) + "."


def synthesize_chapter(
    chapter: LifeChapter,
    episodic_records: list,
    life_events: list,
    goals: list,
    emotional_records: list,
    narrate_fn: Optional[NarrateFn] = None,
    now: Optional[datetime] = None,
) -> ChapterSynthesis:
    """Synthesize and apply a chapter narrative; always returns a grounded result (doc §3.3)."""
    now = now or datetime.now(timezone.utc)
    chapter_episodes = [e for e in episodic_records if e.date >= chapter.start_date]
    moments = extract_defining_moments(chapter_episodes)
    chapter.defining_moments = moments
    chapter.emotional_arc = compute_emotional_arc(emotional_records)

    written = narrate(
        narrate_fn, f"Write the current chapter of their life, which began {chapter.start_date:%d %B %Y}: three to "
        "five sentences, and a title of two to five words that could only belong to this chapter.",
        [*(f"{e.event_date:%d %B %Y}: {e.title}" for e in life_events), *dated(chapter_episodes),
         *(f"Goal: {g.title}" for g in goals)],
        '{"title": str, "summary": the entry, "theme": two or three words, "growth": [what changed, if anything]}')
    synthesis = ChapterSynthesis(
        narrative_summary=str(written.get("summary") or "").strip() or _plain_chapter(moments, life_events),
        primary_theme=str(written.get("theme") or "").strip() or chapter.primary_theme, secondary_themes=[],
        growth_observed=[g for g in written.get("growth") or [] if isinstance(g, str)],
        revised_title=str(written.get("title") or "").strip())

    # Apply to the chapter.
    if synthesis.narrative_summary:
        chapter.narrative_summary = synthesis.narrative_summary
    if synthesis.primary_theme:
        chapter.primary_theme = synthesis.primary_theme
    if synthesis.secondary_themes:
        chapter.secondary_themes = synthesis.secondary_themes
    if synthesis.growth_observed:
        chapter.growth_observed = synthesis.growth_observed
    if synthesis.revised_title:
        chapter.title = synthesis.revised_title
    chapter.synthesis_version += 1
    chapter.last_synthesized_at = now
    return synthesis
