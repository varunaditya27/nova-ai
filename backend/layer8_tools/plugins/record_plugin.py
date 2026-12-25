"""Shared behaviour of the plugins that hold things for the user (architecture doc §9): notes and
reminders differ only in having a time. Removing keeps the row, so everything can be undone."""

from __future__ import annotations

import re
from typing import Optional

from backend.layer8_tools.plugins.base_plugin import ToolPlugin
from backend.layer8_tools.records import Records, ToolRecord
from backend.layer8_tools.schemas import (
    ActionType,
    Capability,
    ConfirmationTier,
    RiskLevel,
    ToolOutcome,
    ToolResult,
)

_AUTO = ConfirmationTier.AUTO.value


def _words(text: str) -> set[str]:
    return {w for w in re.findall(r"\w{3,}", (text or "").lower())}


class RecordPlugin(ToolPlugin):
    name = "records"
    kind = "record"
    required: tuple[str, ...] = ("text",)

    def __init__(self, records: Records) -> None:
        self._records = records

    def capabilities(self) -> list[Capability]:
        k = self.kind
        return [
            Capability("create", ActionType.CREATE.value, f"Add a {k}", default_tier=_AUTO,
                       required_params=list(self.required)),
            Capability("list", ActionType.READ.value, f"Show every {k}", default_tier=_AUTO),
            Capability("complete", ActionType.UPDATE.value, f"Mark a {k} done", default_tier=_AUTO,
                       required_params=["which"]),
            Capability("delete", ActionType.DELETE.value, f"Remove a {k}", default_tier=_AUTO,
                       required_params=["which"]),
            Capability("clear", ActionType.DELETE.value, f"Remove every {k}",
                       default_tier=ConfirmationTier.SOFT.value, risk_level=RiskLevel.MEDIUM.value),
        ]

    def execute(self, operation: str, parameters: dict) -> ToolResult:
        if operation == "create":
            record = ToolRecord(kind=self.kind, text=parameters["text"], due_at=parameters.get("due"),
                                created_at=parameters.get("now"))
            self._records.save(record)
            return self._done(operation, f"Added a {self.kind}: {record.text}", record, f"removed:{record.record_id}")
        if operation == "list":
            rows = self._records.open(self.kind)
            return ToolResult(self.name, operation, result_summary=f"{len(rows)} {self.kind}(s)", data=rows)
        if operation == "clear":
            rows = self._records.open(self.kind)
            for row in rows:
                self._set(row, "removed")
            return ToolResult(self.name, operation, result_summary=f"Removed {len(rows)} {self.kind}(s)", data=rows,
                              undo_token="open:" + ",".join(r.record_id for r in rows))
        record = self.find(parameters["which"])
        if record is None:
            return ToolResult(self.name, operation, ToolOutcome.FAILURE.value,
                              error_message=f"no {self.kind} like that")
        self._set(record, "done" if operation == "complete" else "removed")
        verb = "Marked done" if operation == "complete" else "Removed"
        return self._done(operation, f"{verb}: {record.text}", record, f"open:{record.record_id}")

    def _done(self, operation, summary, record, undo_token) -> ToolResult:
        return ToolResult(self.name, operation, result_summary=summary, data=record, undo_token=undo_token)

    def _set(self, record: ToolRecord, status: str) -> None:
        record.status = status
        self._records.save(record)

    def find(self, which: str) -> Optional[ToolRecord]:
        """The open record they mean, by id or by the words they used for it."""
        rows = self._records.open(self.kind)
        exact = next((r for r in rows if r.record_id == which), None)
        if exact is not None:
            return exact
        wanted = _words(which)
        best = max(rows, key=lambda r: len(wanted & _words(r.text)), default=None)
        return best if best is not None and wanted & _words(best.text) else None

    def undo(self, undo_token: str) -> bool:
        """The token is ``status-to-go-back-to:ids``; it survives a restart because it holds no state."""
        status, _, ids = undo_token.partition(":")
        rows = [r for r in (self._records.get(i) for i in ids.split(",")) if r is not None]
        for row in rows:
            self._set(row, status)
        return bool(rows)


class RemindersPlugin(RecordPlugin):
    name, kind, required = "reminders", "reminder", ("text", "due")


class NotesPlugin(RecordPlugin):
    name, kind = "notes", "note"
