"""SC-5 ResponseClassification (architecture doc §7)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional

from .enums import ResponseType


@dataclass
class ResponseClassification:
    responded: bool = False
    response_type: str = ResponseType.IGNORED.value
    engagement_score: float = 0.0
    response_valence: Optional[float] = None
