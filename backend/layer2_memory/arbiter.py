"""The Memory Arbiter — which memories come to mind (architecture doc §11).

Scores every candidate on the four recall signals, gates it by conversation mode, weighs it by how
strong the memory still is, and returns at most three. Runs after Layer 3, so mood-congruent recall
matches the feeling in *this* message. An empty list is a real answer: the reply brief then tells the
model that nothing relevant is known, which is the confabulation guard.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime

from . import competitive_recall, context_gate, recall_scorer
from .schemas import ConversationMode, EmotionVector, Memory, ScoredMemory

# Mood-congruent bypass (§18.3): a distressed user may be reminded of a closely matching past
# distress even without topical overlap — but only on a near-exact emotional match.
_DISTRESS_VALENCE = -0.3
_EMOTIONAL_MATCH = 0.85
_BYPASS_FLOOR = 0.4          # and never something with nothing at all to do with the message
# A faded memory comes back only when the message is unmistakably about it.
STRONG_CUE = 0.72


def _relevant(components: dict, emotion: EmotionVector, min_semantic: float, archived: bool) -> bool:
    """Three of the four recall signals are query-independent, so without a semantic floor the
    user's "most important" memories surface for any message, even "hey"."""
    semantic = components["semantic"]
    if archived:
        return semantic >= max(STRONG_CUE, min_semantic)
    if semantic >= min_semantic:
        return True
    return (emotion.valence <= _DISTRESS_VALENCE and components["emotional"] >= _EMOTIONAL_MATCH
            and semantic >= _BYPASS_FLOOR)


def recall_memories(
    candidates: list[Memory], query_embedding: list[float], emotion: EmotionVector,
    mode: ConversationMode, now: datetime, *, min_semantic: float,
    label: Callable[[datetime], str],
) -> list[ScoredMemory]:
    """The memories worth having in mind for this message, best first (§11.2, cap in §8.6)."""
    scored: list[ScoredMemory] = []
    for memory in candidates:
        score, components = recall_scorer.score_memory(memory, query_embedding, emotion, now)
        archived = getattr(memory, "is_archived", False)
        if not _relevant(components, emotion, min_semantic, archived):
            continue
        gate = context_gate.gate_value(mode, context_gate.memory_gate_kind(memory))
        strength = max(memory.S_current, STRONG_CUE) if archived else memory.S_current
        scored.append(ScoredMemory(
            memory=memory, recall_score=score, gate_value=gate, components=components,
            effective_score=competitive_recall.effective_score(score, strength, gate),
            fuzzy_temporal_label=label(memory.created_at) if memory.created_at else ""))
    return competitive_recall.select_recall(scored)
