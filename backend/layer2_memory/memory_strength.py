"""Memory Strength decay model.

Every memory is a signal with strength that grows on reinforcement and decays over time.
Importance slows decay, so a life event outcompetes yesterday's small talk months later. Fading
means *archived* (still there, returned only for a strong cue), never deleted: Nova is meant to be
returned to over years, and only the user deletes.
"""

from __future__ import annotations

import math

# Base decay per day. λ = base_decay × (1 − importance): an ordinary memory (0.4) fades
# after about six months, an important one (0.8) after a year and a half, a defining one never.
BASE_DECAY = 0.02

# Strength below this archives the memory.
WEAK_THRESHOLD = 0.1


def decay_rate(importance: float, base_decay: float = BASE_DECAY) -> float:
    """λ = base_decay × (1 − importance). High-importance memories decay slowly."""
    return base_decay * (1.0 - importance)


def decayed_strength(S0: float, decay_rate: float, t_days: float) -> float:
    """S(t) = S0 · exp(−λ·t). Exponential decay over elapsed days."""
    return S0 * math.exp(-decay_rate * t_days)


def reinforce(S_old: float, reinforcement_signal: float) -> float:
    """S_new = S_old + log(1 + signal). Logarithmic returns prevent runaway growth.

    ``reinforcement_signal`` ∈ [0, 1] reflects the strength of the recall context.
    """
    signal = max(0.0, min(1.0, reinforcement_signal))
    return S_old + math.log(1.0 + signal)


def has_faded(S_current: float) -> bool:
    """Whether a memory is weak enough to archive."""
    return S_current < WEAK_THRESHOLD
