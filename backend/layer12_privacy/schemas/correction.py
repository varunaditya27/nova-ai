"""SC-3 correction kinds (architecture doc §5.5)."""

from __future__ import annotations

from enum import Enum


class MemoryCorrectionType(str, Enum):
    EDIT = "edit"
    DOWNGRADE = "downgrade"
    ANCHOR = "anchor"
    EXPIRE = "expire"
    CONFIRM = "confirm"
