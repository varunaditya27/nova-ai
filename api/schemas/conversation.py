"""The conversation: sending a message, reading the thread, speaking."""
from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field

MAX_MESSAGE_CHARS = 8000


class ChatRequest(BaseModel):
    message: str = Field(max_length=MAX_MESSAGE_CHARS)
    session_id: Optional[str] = None
    # Made by the client once per message, so a retry after a dropped connection is not a second turn.
    client_message_id: Optional[str] = Field(default=None, max_length=64)
    # Layer 1 SC-2 implicit signals, measured by the web client (frontend/lib/chat/typingSignals.ts).
    user_typing_started_at: Optional[datetime] = None
    deletion_occurred: bool = False
    deletion_count: int = 0
    peak_draft_length_chars: int = 0
    final_draft_length_chars: int = 0
    is_burst: bool = False
    burst_count: int = 1


class EchoOut(BaseModel):
    """A memory that came to mind while Nova answered."""
    memory_id: Optional[str] = None
    summary: str
    when: Optional[str] = None               # "a few weeks ago"
    created_at: Optional[str] = None


class ChatResponse(BaseModel):
    response: str
    message_id: Optional[str] = None
    conversation_mode: str
    crisis_active: bool
    crisis_tier: Optional[str] = None
    tool_invoked: bool = False
    echoes: list[EchoOut] = []
    session_id: str


class MessageOut(BaseModel):
    message_id: str
    cursor: int = 0                          # monotonic row id; pass the last item's as `before=` to page back
    role: str                                # "user" | "nova"
    content: str
    created_at: Optional[str] = None
    session_key: str = ""
    conversation_mode: Optional[str] = None
    crisis_active: bool = False
    tool_invoked: bool = False
    echoes: list[EchoOut] = []
    bookmarked: bool = False
    bookmark_category: Optional[str] = None
    is_milestone: bool = False
    milestone_label: Optional[str] = None
    from_nova_first: bool = False            # she wrote this without being asked
    redacted: bool = False


class BookmarkIn(BaseModel):
    category: Optional[str] = None


class MilestoneIn(BaseModel):
    label: Optional[str] = None


class VoiceRequest(BaseModel):
    text: str
    conversation_mode: str = "casual"       # the mode /chat returned; mapped to Layer-9 prosody
    voice_id: str | None = None


class TranscribeOut(BaseModel):
    transcript: str
    confidence: float = 0.0
    language: Optional[str] = None
