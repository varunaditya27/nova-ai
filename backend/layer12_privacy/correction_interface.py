"""SC-3 — Memory Correction (architecture doc §5.5).

Corrections are taken seriously and accepted without debate. Pure: changes the memory it is given; the
caller saves it (and re-indexes it when its words changed)."""

from __future__ import annotations

from collections.abc import Callable
from datetime import date, datetime
from typing import Optional

from backend.layer2_memory.schemas import EpisodicMemory
from backend.layer12_privacy.schemas import MemoryCorrectionType

_DOWNGRADED = 0.2


class CorrectionError(ValueError):
    """The correction does not say enough to be carried out."""


def apply_correction(memory: EpisodicMemory, kind: str, *, now: datetime,
                     embed_fn: Callable[[str], list[float]], new_content: Optional[str] = None,
                     expiry_date: Optional[date] = None) -> None:
    if kind == MemoryCorrectionType.EDIT.value:
        if not (new_content or "").strip():
            raise CorrectionError("an edit needs the new wording")
        memory.summary = new_content.strip()
        memory.embedding = embed_fn(memory.summary)       # or it would be recalled by its old meaning
        memory.is_user_confirmed = True
    elif kind == MemoryCorrectionType.ANCHOR.value:       # never fades
        memory.is_anchored, memory.is_archived, memory.decay_rate = True, False, 0.0
        memory.importance_score, memory.S_current = max(memory.importance_score, 0.95), 1.0
    elif kind == MemoryCorrectionType.DOWNGRADE.value:    # "this isn't a big deal"
        memory.is_user_downgraded, memory.is_anchored = True, False
        memory.importance_score = min(memory.importance_score, _DOWNGRADED)
    elif kind == MemoryCorrectionType.EXPIRE.value:       # gone after a date they choose
        if expiry_date is None:
            raise CorrectionError("choose the day it should be forgotten")
        memory.auto_expiry_date = expiry_date
    elif kind == MemoryCorrectionType.CONFIRM.value:
        memory.is_user_confirmed = True
    else:
        raise CorrectionError(f"unknown correction: {kind}")
    memory.last_corrected_at = now
