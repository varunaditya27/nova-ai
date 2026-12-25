"""Schemas for Layer 8: a thing she keeps, a thing she did, and a thing she wants a yes for."""

from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional


@dataclass
class ToolRecord:
    text: str
    kind: str                                    # "reminder" | "note"
    due_at: Optional[datetime] = None
    status: str = "open"                         # open | done | removed: the row stays, so it can come back
    record_id: str = field(default_factory=lambda: uuid.uuid4().hex)
    created_at: Optional[datetime] = None
    fired_at: Optional[datetime] = None          # when Nova actually said it
    source_message_ids: list[str] = field(default_factory=list)


@dataclass
class Action:
    """Something she changed for them. ``undo_token``: the status to go back to, and whose."""
    tool_name: str
    operation: str
    result_summary: str
    undo_token: str
    timestamp: datetime
    undone: bool = False
    source_message_id: str = ""
    action_id: str = field(default_factory=lambda: uuid.uuid4().hex)


@dataclass
class Waiting:
    """An action that needs their yes. It can run once, for this action only, and not for long."""
    tool: str
    operation: str
    asked_at: datetime
    session_id: str = ""


@dataclass
class Answer:
    """What came of a request. Nothing set: there was nothing like that to change."""
    asks_first: str = ""                         # the id that a yes goes with
    missing: str = ""                            # "text" | "due" | "which"
    records: Optional[list[ToolRecord]] = None
    action: Optional[Action] = None
