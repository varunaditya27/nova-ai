"""SC-1 — one action waiting for the user's yes (architecture doc §5.1)."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Optional


@dataclass
class Pending:
    tool_name: str
    operation: str
    parameters: dict
    action_type: str
    description: str
    tier: str
    reversible: bool
    user_id: str
    session_id: Optional[str]
    asked_at: datetime = field(default_factory=lambda: datetime.now(UTC))
