"""What a reply brought back, for the small dismissible note under it."""
from __future__ import annotations


def project_echoes(recalled) -> list[dict]:
    return [{"memory_id": str(s.memory.memory_id), "summary": s.memory.summary[:200],
             "when": s.fuzzy_temporal_label or None,
             "created_at": s.memory.created_at.isoformat() if s.memory.created_at else None}
            for s in recalled or []]
