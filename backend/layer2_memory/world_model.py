"""What is going on in their life, and what helps. Situations have a beginning and an end: one mentioned in January was
still "currently going through" in December before they did. The ended ones stay, for when a stretch of time comes up."""

from __future__ import annotations

import re
from datetime import datetime, timedelta
from typing import Optional

from .schemas import LifeSituation, Stressor, TriggerPattern, UserWorldModel

QUIET_AFTER_DAYS = 45
_STRESS_INTENSITY = 0.6


def _words(text: str) -> set[str]:
    return {w for w in re.findall(r"\w{3,}", text.lower())}


def _same(a: str, b: str) -> bool:
    left, right = _words(a), _words(b)
    return bool(left and right) and len(left & right) / min(len(left), len(right)) >= 0.6


def current_situations(uwm: Optional[UserWorldModel], now: datetime) -> list[LifeSituation]:
    """Active ones that came up recently, latest first."""
    if uwm is None:
        return []
    horizon = now - timedelta(days=QUIET_AFTER_DAYS)
    seen = [(s.last_mentioned_at or s.started_at, s) for s in uwm.life_context.active_situations
            if s.status == "active"]
    live = [(when, s) for when, s in seen if when is None or when >= horizon]
    return [s for _, s in sorted(live, key=lambda p: p[0] or horizon, reverse=True)]


def current_stressors(uwm: Optional[UserWorldModel], now: datetime) -> list[Stressor]:
    """What Layer 3's background state weighs: the stressful half of what is currently going on."""
    return [Stressor(intensity=s.emotional_weight, duration_days=(now - s.started_at).days if s.started_at else 0)
            for s in current_situations(uwm, now) if s.emotional_weight > 0]


def situations_during(uwm: Optional[UserWorldModel], start: datetime, end: datetime) -> list[LifeSituation]:
    """What was going on between two moments, longest-running first. One that went quiet counts until it last came up."""
    if uwm is None:
        return []
    during = [s for s in uwm.life_context.active_situations
              if s.started_at and s.started_at < end and (s.ended_at or s.last_mentioned_at or s.started_at) >= start]
    return sorted(during, key=lambda s: s.started_at)


def note_situation(uwm: UserWorldModel, what: str, stressful: bool, now: datetime, source_message_id: str) -> None:
    """Start a situation, or refresh the one this is another mention of."""
    existing = next((s for s in uwm.life_context.active_situations
                     if s.status == "active" and _same(s.description, what)), None)
    if existing is None:
        existing = LifeSituation(started_at=now)
        uwm.life_context.active_situations.append(existing)
    existing.description, existing.last_mentioned_at = what, now
    existing.emotional_weight = _STRESS_INTENSITY if stressful else 0.0
    if source_message_id:
        existing.source_message_ids.append(source_message_id)


def end_situation(uwm: UserWorldModel, situation_id: str, now: datetime) -> bool:
    for s in uwm.life_context.active_situations:
        if str(s.situation_id) == str(situation_id) and s.status == "active":
            s.status, s.ended_at = "ended", now
            return True
    return False


def note_support(uwm: UserWorldModel, helps: list[str], upsets: list[str], source_message_id: str) -> None:
    """What the user said helps or upsets them (§7.5): only ever their own words about themselves."""
    psych = uwm.psychological_model
    if helps:
        psych.preferred_support_style = "; ".join(helps)
        psych.support_source_message_ids = [source_message_id]
    for text in upsets:
        known = next((t for t in psych.known_triggers if _same(t.description, text)), None)
        if known is None:
            known = TriggerPattern(description=text, evidence_count=1)
            psych.known_triggers.append(known)
        else:
            known.evidence_count += 1
        known.source_message_ids.append(source_message_id)
