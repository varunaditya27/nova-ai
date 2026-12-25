"""What the Tool Manager needs from a plugin (architecture doc §9): what it can do, doing it, and undoing it."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Optional

from backend.layer8_tools.schemas import (
    Capability,
    ToolResult,
)


class ToolPlugin(ABC):
    """Uniform interface the Tool Manager calls every integration through."""

    name: str = "plugin"

    @abstractmethod
    def capabilities(self) -> list[Capability]:
        """Operations this plugin exposes, with risk/param metadata."""

    @abstractmethod
    def execute(self, operation: str, parameters: dict) -> ToolResult:
        """Perform ``operation`` with ``parameters`` and return a ToolResult."""

    # ── Helpers shared by all plugins ─────────────────────────────────────────
    def capability_for(self, operation: str) -> Optional[Capability]:
        for cap in self.capabilities():
            if cap.operation == operation:
                return cap
        return None

    # ── Overridable defaults ──────────────────────────────────────────────────
    def undo(self, undo_token: str) -> bool:
        """Reverse a prior action. Base default: nothing is undoable."""
        return False
