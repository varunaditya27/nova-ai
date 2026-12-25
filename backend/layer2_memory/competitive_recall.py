"""SC-6 · Competitive Recall — effective score and the 3-memory cap (§8.4, §8.6).

Candidate memories are scored (recall_scorer), gated (context_gate), and combined into an
effective score. The final selection returns the top-3 by effective score — fewer than 1 feels
forgetful, more than 3 feels omniscient and creepy.
"""

from __future__ import annotations

from .schemas import ScoredMemory

# Maximum memories surfaced per retrieval call (§8.6).
MAX_RECALL = 3


def effective_score(recall_score: float, s_current: float, gate_value: float) -> float:
    """EffectiveScore = RecallScore × S(t) × G(context, memory_type) (§8.5)."""
    return recall_score * s_current * gate_value


def select_recall(scored: list[ScoredMemory], cap: int = MAX_RECALL) -> list[ScoredMemory]:
    """Top-``cap`` memories by effective score, descending (§8.6).

    Memories fully suppressed by the gate (effective score 0) are dropped — surfacing a
    zero-relevance memory is worse than surfacing nothing.
    """
    live = [s for s in scored if s.effective_score > 0.0]
    live.sort(key=lambda s: s.effective_score, reverse=True)
    return live[:cap]
