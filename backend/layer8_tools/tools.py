"""SC-2 — reminders and notes: do it, or ask first, or say what is missing.

The two differ only in one having a time. Clearing everything needs an explicit yes, and "yes" said to something else must
not count: the yes goes with an id, works once, and runs out. Everything can be undone, also after a restart: an
action remembers what to go back to."""

from __future__ import annotations

import re
import uuid
from datetime import datetime, timedelta
from typing import Optional, Protocol

from backend.layer8_tools.schemas import Action, Answer, ToolRecord, Waiting

KINDS = {"reminders": "reminder", "notes": "note"}
_NEEDS = {("reminders", "create"): ("text", "due"), ("notes", "create"): ("text",)}
_DONE = {"complete": ("done", "Marked done"), "delete": ("removed", "Removed")}
_YES_LASTS = timedelta(minutes=15)


class Records(Protocol):
    def save(self, record: ToolRecord) -> None: ...
    def get(self, record_id: str) -> Optional[ToolRecord]: ...
    def open(self, kind: str) -> list[ToolRecord]: ...


class Actions(Protocol):
    def save(self, action: Action) -> None: ...
    def get(self, action_id: str) -> Optional[Action]: ...


_FILLER = {"the", "that", "this", "and", "for", "about", "out", "you", "your", "can", "please", "actually", "one"}


def _words(text: str) -> set[str]:
    return set(re.findall(r"\w{3,}", text.lower())) - _FILLER           # "the licence one" is not "take the laundry out"


class Tools:
    def __init__(self, records: Records, actions: Actions) -> None:
        self.records, self.actions = records, actions
        self._waiting: dict[str, Waiting] = {}

    def request(self, tool: str, operation: str, given: dict, now: datetime, session_id: str = "") -> Answer:
        """``given``: text and due to create, ``which`` (an id or their words for it) to complete or delete."""
        if operation == "list":
            return Answer(records=self.records.open(KINDS[tool]))
        if operation == "clear":
            request_id = uuid.uuid4().hex
            self._waiting[request_id] = Waiting(tool, operation, now, session_id)
            return Answer(asks_first=request_id)
        missing = next((n for n in _NEEDS.get((tool, operation), ("which",)) if not given.get(n)), "")
        if missing:
            return Answer(missing=missing)
        if operation == "create":
            record = ToolRecord(kind=KINDS[tool], text=given["text"], due_at=given.get("due"), created_at=now)
            self.records.save(record)
            return self._did(tool, operation, f"Added a {record.kind}: {record.text}", "removed", [record], now)
        record = self._find(tool, given["which"])
        if record is None:
            return Answer()
        status, verb = _DONE[operation]
        self._set([record], status)
        return self._did(tool, operation, f"{verb}: {record.text}", "open", [record], now)

    def _did(self, tool: str, operation: str, summary: str, back_to: str, records: list[ToolRecord],
             now: datetime) -> Answer:
        action = Action(tool, operation, summary, f"{back_to}:{','.join(r.record_id for r in records)}", now)
        self.actions.save(action)
        return Answer(records=records, action=action)

    def _set(self, records: list[ToolRecord], status: str) -> None:
        for record in records:
            record.status = status
            self.records.save(record)

    def _find(self, tool: str, which: str) -> Optional[ToolRecord]:
        rows, wanted = self.records.open(KINDS[tool]), _words(which)
        exact = next((r for r in rows if r.record_id == which), None)
        best = max(rows, key=lambda r: len(wanted & _words(r.text)), default=None)
        return exact or (best if best is not None and wanted & _words(best.text) else None)

    def waiting(self, now: datetime) -> dict[str, Waiting]:
        self._waiting = {k: w for k, w in self._waiting.items() if now - w.asked_at < _YES_LASTS}
        return dict(self._waiting)

    def confirm(self, request_id: str, now: datetime) -> Optional[Answer]:
        """None when the id is unknown, used or expired."""
        asked = self.waiting(now).get(request_id)
        if asked is None:
            return None
        del self._waiting[request_id]
        rows = self.records.open(KINDS[asked.tool])
        self._set(rows, "removed")
        return self._did(asked.tool, asked.operation, f"Removed {len(rows)} {asked.tool}", "open", rows, now)

    def deny(self, request_id: str) -> bool:
        return self._waiting.pop(request_id, None) is not None

    def came_from(self, action: Action, message_ids: list[str]) -> None:
        """The messages it was asked in, so that forgetting them reaches it."""
        action.source_message_id = message_ids[-1]
        self.actions.save(action)
        if action.operation == "create":
            for record in self._of(action):
                record.source_message_ids = message_ids
                self.records.save(record)

    def _of(self, action: Action) -> list[ToolRecord]:
        ids = action.undo_token.partition(":")[2].split(",")
        return [r for r in map(self.records.get, ids) if r is not None]

    def undo(self, action_id: str) -> bool:
        action = self.actions.get(action_id)
        rows = [] if action is None or action.undone else self._of(action)
        if not rows:
            return False
        self._set(rows, action.undo_token.partition(":")[0])
        action.undone = True
        self.actions.save(action)
        return True
