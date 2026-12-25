"""SC-4 generation types (architecture doc §6)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass
class ProactiveValidationResult:
    passed: bool = True
    issue: Optional[str] = None
