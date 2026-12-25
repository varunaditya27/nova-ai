"""SC-2 — Pacing: how fast the finished reply appears (doc §4).

The whole reply already exists and has passed the safety checks; this only decides how long each word
waits before it is shown. There is no pretend thinking time: on a local model the real kind is
long enough. ``rng`` is injected so tests are deterministic."""

from __future__ import annotations

import random as _random

_WORD_MS = {"casual": 40, "technical_discussion": 25, "goal_planning": 40, "life_review": 50,
            "celebration": 40, "social_coaching": 50, "emotional_support": 60, "crisis": 45}
_SENTENCE_MS = {"casual": 120, "technical_discussion": 60, "goal_planning": 150, "life_review": 220,
                "celebration": 80, "social_coaching": 220, "emotional_support": 320, "crisis": 250}
_NIGHT = {"late_night": 1.25}
_FLOOR_MS = 15
_LONGEST_MS = 9000             # a long answer speeds up rather than making them watch it type


def word_delays(words: list[str], mode: str, band: str, rng=_random) -> list[int]:
    """Milliseconds each word waits before appearing."""
    slower = _NIGHT.get(band, 1.0)
    delays, sentence_ended = [], False
    for word in words:
        delay = _WORD_MS.get(mode, 40) * rng.gauss(1.0, 0.12)
        if sentence_ended:
            delay += _SENTENCE_MS.get(mode, 120)
        delays.append(max(_FLOOR_MS, int(delay * slower)))
        sentence_ended = word.rstrip().rstrip("\"')*").endswith((".", "?", "!", "…"))
    squeeze = min(1.0, _LONGEST_MS / max(1, sum(delays)))
    return [int(d * squeeze) for d in delays]
