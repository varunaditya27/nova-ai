"""SC-7 Forgetting & Consolidation Engine output types (docs/layer-2-architecture.md)."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Optional

from .episodic import EpisodicMemory


@dataclass
class EpisodicCluster:
    members: list[EpisodicMemory] = field(default_factory=list)

    @property
    def most_recent_episode(self) -> Optional[EpisodicMemory]:
        dated = [e for e in self.members if e.created_at is not None]
        if dated:
            return max(dated, key=lambda e: e.created_at)
        return self.members[0] if self.members else None
