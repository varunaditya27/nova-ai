"""SC-6 recall output (docs/layer-2-architecture.md)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Union

from .episodic import EpisodicMemory
from .semantic import SemanticMemory

Memory = Union[EpisodicMemory, SemanticMemory]


@dataclass
class ScoredMemory:
    memory: Memory
    recall_score: float = 0.0
    effective_score: float = 0.0
    gate_value: float = 1.0
    components: dict = field(default_factory=dict)
    fuzzy_temporal_label: str = ""
