"""How the last two weeks have been: the person, not the message. Read from the moods on record and from
what is weighing on them; it colours the reading of a message and never overrides it."""

from __future__ import annotations

import math
from collections.abc import Sequence
from datetime import datetime
from statistics import pstdev

from backend.layer3_reasoning.schemas import BackgroundEmotionalState, BESLabel

WINDOW_DAYS = 14
_ENOUGH = 3                    # moods before anything can be said
_TREND = 0.02                  # change per day that counts as one
_HEAVY_LOAD = 0.7
_VOLATILE = 0.5
_MONTH = 30


def slope(xs: Sequence[float], ys: Sequence[float]) -> float:
    """Least squares; 0 for fewer than two different points."""
    mean_x, mean_y = sum(xs) / len(xs), sum(ys) / len(ys)
    spread = sum((x - mean_x) ** 2 for x in xs)
    return sum((x - mean_x) * (y - mean_y) for x, y in zip(xs, ys)) / spread if spread else 0.0


def load(stressors) -> float:
    """0 to 1: how much is weighing on them, the newest most."""
    return min(1.0, sum(s.intensity / max(1.0, s.duration_days / _MONTH) for s in stressors) / 3)


def _label(average: float, trend: float, weight: float, spread: float) -> BESLabel:
    if weight >= _HEAVY_LOAD and average < 0.3:
        return BESLabel.SIGNIFICANT_NEGATIVE_DRIFT
    if average < -0.05 and trend >= _TREND:
        return BESLabel.IMPROVING
    if -0.2 <= average <= 0.3 and trend <= -_TREND:
        return BESLabel.DETERIORATING
    if spread > _VOLATILE and abs(trend) < _TREND:
        return BESLabel.VOLATILE
    if average > 0.3:
        return BESLabel.STABLE_POSITIVE
    if average >= -0.2:
        return BESLabel.STABLE_NEUTRAL
    return BESLabel.MILD_NEGATIVE_DRIFT if average >= -0.5 else BESLabel.SIGNIFICANT_NEGATIVE_DRIFT


def compute_background_state(moods, now: datetime, active_stressors=()) -> BackgroundEmotionalState:
    recent = sorted((m for m in moods if (now - m.created_at).days <= WINDOW_DAYS), key=lambda m: m.created_at)
    if len(recent) < _ENOUGH:
        return BackgroundEmotionalState()
    felt = [m.emotion_vector.valence for m in recent]
    weights = [math.exp(-0.1 * age) for age in range(len(felt) - 1, -1, -1)]          # the latest count most
    average = sum(v * w for v, w in zip(felt, weights)) / sum(weights)
    days = [(m.created_at - recent[0].created_at).days for m in recent]
    return BackgroundEmotionalState(_label(average, slope(days, felt), load(active_stressors), pstdev(felt)).value)
