"""Tests for SC-1 Life Narrative Engine — chapter synthesis (architecture doc §3.3)."""

from datetime import date, timedelta

from backend.layer10_longitudinal import life_narrative_engine as lne
from backend.layer10_longitudinal.schemas import (
    EpisodicRecord,
    LifeChapter,
)

START = date(2025, 1, 1)


def _chapter():
    return LifeChapter(title="The Internship Search", start_date=START,
                       end_date=START + timedelta(days=90), is_current=False)


def _ep(days, importance=0.5, intensity=0.5, anchor=False, title="chat", topics=None):
    return EpisodicRecord(episode_id=f"ep{days}", date=START + timedelta(days=days),
                          importance_score=importance, emotional_intensity=intensity,
                          is_life_event_anchor=anchor, title=title, topics=topics or [])


# ── Defining moment extraction (§3.3 step 1) ─────────────────────────────────
def test_extract_defining_moments_by_significance():
    eps = [_ep(1, importance=0.9), _ep(2, importance=0.2), _ep(3, intensity=0.8),
           _ep(4, anchor=True), _ep(5, importance=0.3, intensity=0.3)]
    moments = lne.extract_defining_moments(eps)
    assert len(moments) == 3       # the 0.9 / 0.8-intensity / anchor episodes


# ── LLM-driven synthesis (§3.3) ──────────────────────────────────────────────




# ── Grounded fallback (§13.3 — never fabricate) ──────────────────────────────




