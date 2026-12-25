"""The Memory Arbiter — which moments come to mind (architecture doc §8, §11).

What the message is about decides. Mood, how strong the memory still is and how much it mattered only
settle near-ties. (They used to be 60% of the score. On a year of memories the right one came first for 16
of 30 cues; ordered by meaning it does for 28. ``python -m evals recall`` measures it.)

An empty list is a real answer: the reply brief then says that nothing relevant is known, which is the
confabulation guard.
"""

from __future__ import annotations

import math
from collections.abc import Callable
from datetime import datetime

from .embedding import cosine_similarity
from .schemas import EmotionVector, EpisodicMemory, ScoredMemory

MAX_RECALL = 3               # more than this feels like being watched (§8.6)
_MARGIN = 0.12               # a memory this much further off than the best one is about something else
_FADED = 0.05                # what has faded needs a slightly plainer cue
_MOOD, _STRENGTH, _WEIGHT = 0.06, 0.03, 0.03
_CALM = 0.2                  # below this there is no mood to match


def same_mood(memory: EmotionVector, now: EmotionVector) -> float:
    """Mood-congruent recall: 1 for the same feeling, falling to 0; nothing when they feel nothing much."""
    distance = (memory.valence - now.valence) ** 2 + (memory.arousal - now.arousal) ** 2
    return math.exp(-2.0 * distance) * max(0.0, min(1.0, (abs(now.valence) - _CALM) / (1 - _CALM)))


def recall_memories(candidates: list[EpisodicMemory], cue: list[float], emotion: EmotionVector, *,
                    min_semantic: float, label: Callable[[datetime], str], cap: int = MAX_RECALL) -> list[ScoredMemory]:
    """The moments worth having in mind for this message, best first."""
    found = []
    for memory in candidates:
        about = cosine_similarity(memory.embedding, cue)
        if about < min_semantic + (_FADED if memory.is_archived else 0.0):
            continue
        score = (about + _MOOD * same_mood(memory.emotion_vector, emotion)
                 + _STRENGTH * min(1.0, memory.S_current) + _WEIGHT * memory.importance_score)
        found.append(ScoredMemory(memory=memory, similarity=about, score=score,
                                  fuzzy_temporal_label=label(memory.created_at) if memory.created_at else ""))
    found.sort(key=lambda s: s.score, reverse=True)
    return [s for s in found[:cap] if s.score >= found[0].score - _MARGIN]
