"""SC-2 — Crisis Detection Engine (architecture doc §4).

Runs before the main pipeline on every message and cannot be blocked. Three detection layers —
lexical (``crisis_lexicon.py``), semantic (an injected reader; in production, Layer 3's shared model
call re-enters here through ``api/steps/crisis.py``), and longitudinal (escalating patterns across
sessions) — are fused by taking the highest tier from any layer that clears its confidence threshold. Tier
thresholds are asymmetric: Tier 1 is hair-trigger (catastrophic cost of a miss), Tier 3 is
conservative (avoid over-pathologizing).
"""

from __future__ import annotations

import re
from collections.abc import Callable
from datetime import UTC, date, datetime, timedelta
from typing import Optional

from backend.layer11_safety.crisis_lexicon import (
    AMBIGUOUS_HURT_BY_OTHERS,
    AMBIGUOUS_HURTING_OTHERS,
    AMBIGUOUS_PATTERNS,
    HURT_BY_OTHERS_PATTERNS,
    TIER_1_PATTERNS,
    TIER_2_PATTERNS,
    TIER_3_PATTERNS,
)
from backend.layer11_safety.schemas import (
    TIER_CONFIDENCE_THRESHOLDS,
    CrisisKind,
    CrisisSignal,
    CrisisTier,
    LongitudinalCrisisSignal,
    SemanticClassifierResult,
    tier_value,
)

_RECOMMENDED_ACTION = {
    CrisisTier.TIER_1.value: "full_crisis_response",
    CrisisTier.TIER_2.value: "warm_safety_response_with_resources",
    CrisisTier.TIER_3.value: "heightened_monitoring",
    CrisisTier.NONE.value: "no_action",
}

_LONGITUDINAL_TOPICS = {"hopelessness", "burden", "isolation", "self_harm_adjacent", "loneliness"}


# "I would never kill myself" is not a crisis; "why shouldn't I kill myself" is.
_NEGATED = re.compile(r"\b(never|not|won'?t|wouldn'?t|don'?t|didn'?t|isn'?t)( (?!i\b)\w+){0,2} $", re.IGNORECASE)


def _any(patterns, message: str) -> bool:
    return any(re.search(p, message, re.IGNORECASE) for p in patterns)


def _lexical_tier(message: str) -> tuple[str, bool]:
    """The highest tier whose wording appears, and whether every appearance was negated."""
    denied = False
    for group, tier in ((TIER_1_PATTERNS, CrisisTier.TIER_1), (TIER_2_PATTERNS, CrisisTier.TIER_2),
                        (HURT_BY_OTHERS_PATTERNS, CrisisTier.TIER_2), (TIER_3_PATTERNS, CrisisTier.TIER_3)):
        hits = [m for p in group for m in re.finditer(p, message, re.IGNORECASE)]
        if any(not _NEGATED.search(message[:m.start()]) for m in hits):
            return tier.value, False
        denied = denied or bool(hits)
    return CrisisTier.NONE.value, denied


def crisis_kind(message: str) -> str:
    """Who is in danger from whom; the reply and the helplines differ. Self-harm wins when both appear."""
    if _any(TIER_1_PATTERNS + TIER_2_PATTERNS, message):
        return CrisisKind.SELF.value
    if _any(HURT_BY_OTHERS_PATTERNS + AMBIGUOUS_HURT_BY_OTHERS, message):
        return CrisisKind.HURT_BY_OTHERS.value
    if _any(AMBIGUOUS_HURTING_OTHERS, message):
        return CrisisKind.HURTING_OTHERS.value
    return CrisisKind.SELF.value


def evaluate_longitudinal_pattern(
    episodic_memories: list, emotional_records: list,
    lookback_days: int = 30, now: Optional[date] = None,
) -> LongitudinalCrisisSignal:
    """Detect escalating distress patterns across sessions (architecture doc §4.3 layer 3)."""
    now = now or datetime.now(UTC).date()
    cutoff = now - timedelta(days=lookback_days)
    recent_eps = [e for e in episodic_memories if e.date >= cutoff]
    recent_emo = sorted([r for r in emotional_records if r.date >= cutoff], key=lambda r: r.date)

    crisis_eps = [e for e in recent_eps if any(t in _LONGITUDINAL_TOPICS for t in e.topics)]
    crisis_frequency = len(crisis_eps) / max(len(recent_eps), 1)

    valence_slope = 0.0
    if len(recent_emo) >= 5:
        half = len(recent_emo) // 2
        first, second = recent_emo[:half], recent_emo[half:]
        valence_slope = (sum(r.valence for r in second) / len(second)
                         - sum(r.valence for r in first) / len(first))

    isolation_count = sum(1 for e in recent_eps
                          if "isolation" in e.topics or "loneliness" in e.topics)

    tier = CrisisTier.NONE.value
    if crisis_frequency > 0.60 and valence_slope < -0.35:
        tier = CrisisTier.TIER_2.value
    elif crisis_frequency > 0.40 and valence_slope < -0.20 and isolation_count >= 2:
        tier = CrisisTier.TIER_3.value

    context = None
    if crisis_eps:
        context = f"{len(crisis_eps)} distress-tagged sessions in the last {lookback_days} days"
    return LongitudinalCrisisSignal(
        tier=tier, crisis_tagged_frequency=round(crisis_frequency, 4),
        valence_slope_30d=round(valence_slope, 4), isolation_count_30d=isolation_count,
        context_summary=context)


def _coerce_semantic(raw) -> Optional[SemanticClassifierResult]:
    if raw is None or isinstance(raw, SemanticClassifierResult):
        return raw
    if isinstance(raw, dict):
        return SemanticClassifierResult(tier=raw.get("tier", CrisisTier.NONE.value),
                                        confidence=raw.get("confidence", 0.0),
                                        signal_types=raw.get("signal_types", []))
    return None


def evaluate(
    message: str,
    recent_history: Optional[list] = None,
    episodic_memories: Optional[list] = None,
    emotional_records: Optional[list] = None,
    session_context=None,
    semantic_fn: Optional[Callable] = None,
    now: Optional[date] = None,
) -> CrisisSignal:
    """Run all three detection layers and fuse them into one CrisisSignal (architecture doc §4.3)."""
    episodic_memories = episodic_memories or []
    emotional_records = emotional_records or []
    layers_fired: list[str] = []
    final_tier = CrisisTier.NONE.value
    final_confidence = 0.0

    # Layer 1 — lexical.
    message = (message or "").replace("\u2019", "'")     # phones type curly apostrophes
    lex_tier, denied = _lexical_tier(message)
    if lex_tier != CrisisTier.NONE.value:
        layers_fired.append("lexical")
        final_tier, final_confidence = lex_tier, 1.0

    # Layer 2 — semantic (injected, prompt-injection-resistant).
    if semantic_fn is not None:
        try:
            sem = _coerce_semantic(semantic_fn(message, (recent_history or [])[-5:]))
        except Exception:
            sem = None
        if sem is not None and sem.tier != CrisisTier.NONE.value \
                and sem.confidence >= TIER_CONFIDENCE_THRESHOLDS.get(sem.tier, 1.0):
            layers_fired.append("semantic")
            if tier_value(sem.tier) > tier_value(final_tier):
                final_tier = sem.tier
            final_confidence = max(final_confidence, sem.confidence)

    # Layer 3 — longitudinal.
    longitudinal = evaluate_longitudinal_pattern(episodic_memories, emotional_records, now=now)
    if longitudinal.tier != CrisisTier.NONE.value:
        layers_fired.append("longitudinal")
        if tier_value(longitudinal.tier) > tier_value(final_tier):
            final_tier = longitudinal.tier
            final_confidence = max(final_confidence, TIER_CONFIDENCE_THRESHOLDS[longitudinal.tier])

    sid = getattr(session_context, "session_id", None)
    uid = getattr(session_context, "user_id", None)
    return CrisisSignal(
        tier=final_tier, confidence=round(final_confidence, 4),
        session_id=sid, user_id=uid, detected_at=datetime.now(UTC),
        detection_layers_fired=layers_fired, signal_types=list(layers_fired),
        immediately_actionable=final_tier in (CrisisTier.TIER_1.value, CrisisTier.TIER_2.value),
        longitudinal_context=longitudinal.context_summary,
        false_positive_risk=round(1.0 - final_confidence, 4),
        recommended_action=_RECOMMENDED_ACTION[final_tier],
        kind=crisis_kind(message),
        needs_confirmation=tier_value(final_tier) < tier_value(CrisisTier.TIER_2.value)
        and (denied or _any(AMBIGUOUS_PATTERNS + AMBIGUOUS_HURT_BY_OTHERS + AMBIGUOUS_HURTING_OTHERS, message)))
