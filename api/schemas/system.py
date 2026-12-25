"""Tools, safety, and the machinery."""
from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field


class ReadyOut(BaseModel):
    status: Literal["ready", "not_ready"]
    missing: Optional[Literal["database", "ollama", "model"]] = None
    model: Optional[str] = None          # which one to pull


class ToolConfirmationOut(BaseModel):
    """Something Nova wants a yes for. It can be undone afterwards all the same."""
    request_id: str
    tool_name: str
    operation: str


class ToolActionOut(BaseModel):
    action_id: str
    tool_name: str
    operation: str
    result_summary: str
    done_at: Optional[str] = None
    undone: bool = False


class ToolResultOut(BaseModel):
    ok: bool                                 # false: there was nothing like that
    result_summary: str = ""


class ToolRecordOut(BaseModel):
    """A reminder or a note Nova is holding."""
    record_id: str
    kind: str
    text: str
    due_at: Optional[str] = None


class ToolRecordIn(BaseModel):
    text: str
    due_at: Optional[str] = None


class SafetyEventOut(BaseModel):
    tier: str
    kind: str = "self"
    detected_at: Optional[str] = None


class SessionOut(BaseModel):
    session_key: str
    turn_count: int = 0
    ended_at: Optional[str] = None
    note: str = ""                       # Nova's log of it, once it is over
    first_message_id: Optional[str] = None


class SittingNoteIn(BaseModel):
    note: str = Field(min_length=1, max_length=1000)


class ProactiveItemOut(BaseModel):
    message: str
    message_id: str


class JobRunOut(BaseModel):
    job: str
    result: dict = {}


class JobStatusOut(BaseModel):
    job: str
    every_minutes: int
    last_run: Optional[str] = None
    last_result: dict = {}
