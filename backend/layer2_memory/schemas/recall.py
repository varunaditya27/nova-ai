"""What recall returns (docs/layer-2-architecture.md)."""

from __future__ import annotations

from dataclasses import dataclass

from .episodic import EpisodicMemory


@dataclass
class ScoredMemory:
    memory: EpisodicMemory
    similarity: float = 0.0              # to the message
    score: float = 0.0
    fuzzy_temporal_label: str = ""       # "a few weeks ago"
