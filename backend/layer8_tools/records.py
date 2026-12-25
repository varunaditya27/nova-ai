"""The store Layer 8's plugins write to: one kind of thing the user asked Nova to hold on to.

``InMemoryRecords`` backs tests; ``infra/db/tool_record_store.py`` is the real one."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional, Protocol


@dataclass
class ToolRecord:
    text: str
    kind: str                                    # "reminder" | "note"
    due_at: Optional[datetime] = None
    status: str = "open"                         # open | done | removed
    record_id: str = field(default_factory=lambda: uuid.uuid4().hex)
    created_at: Optional[datetime] = None
    fired_at: Optional[datetime] = None          # when Nova actually said it


class Records(Protocol):
    def save(self, record: ToolRecord) -> None: ...
    def get(self, record_id: str) -> Optional[ToolRecord]: ...
    def open(self, kind: str) -> list[ToolRecord]: ...


class InMemoryRecords:
    def __init__(self) -> None:
        self._rows: dict[str, ToolRecord] = {}

    def save(self, record: ToolRecord) -> None:
        self._rows[record.record_id] = record

    def get(self, record_id: str) -> Optional[ToolRecord]:
        return self._rows.get(record_id)

    def open(self, kind: str) -> list[ToolRecord]:
        return [r for r in self._rows.values() if r.kind == kind and r.status == "open"]
