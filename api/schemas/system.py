"""Tools, safety, and the machinery."""
from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field


class ReadyOut(BaseModel):
    status: Literal["ready", "not_ready"]
    missing: Optional[Literal["database", "ollama", "model"]] = None
    model: Optional[str] = None          # which one to pull


class ToolConfirmationOut(BaseModel):
    request_id: str
    tool_name: str
    action_type: str
    action_description: str
    tier: str
    reversible: bool = True


class ToolActionOut(BaseModel):
    action_id: str
    tool_name: str
    operation: str
    action_type: str
    outcome: str
    result_summary: str = ""
    undone: bool = False


class ToolResultOut(BaseModel):
    ok: bool
    tool_name: str = ""
    operation: str = ""
    outcome: str = ""
    result_summary: str = ""
    error_message: Optional[str] = None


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
    confidence: float = 0.0
    detected_at: Optional[str] = None
    signal_types: list = []


class OnboardingOut(BaseModel):
    cold_start_active: bool
    session_index: int = 0


class SessionOut(BaseModel):
    session_key: str
    turn_count: int = 0
    began_at: Optional[str] = None
    ended_at: Optional[str] = None
    note: str = ""                       # Nova's log of it, once it is over
    first_message_id: Optional[str] = None


class SittingNoteIn(BaseModel):
    note: str = Field(min_length=1, max_length=1000)


class ProactiveItemOut(BaseModel):
    item_id: str
    item_type: str
    status: str
    message: str = ""
    message_id: str = ""
    sent_at: Optional[str] = None


class JobRunOut(BaseModel):
    job: str
    result: dict = {}


class JobStatusOut(BaseModel):
    job: str
    every_minutes: int
    last_run: Optional[str] = None
    last_result: dict = {}
