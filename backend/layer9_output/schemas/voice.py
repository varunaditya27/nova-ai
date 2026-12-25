"""Voice contracts (doc §5): what the speech services give back."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional


@dataclass
class AudioResult:
    audio_bytes: bytes = b""
    content_type: str = "audio/mpeg"
    ok: bool = True
    error: Optional[str] = None


@dataclass
class TranscriptResult:
    transcript: str = ""
    confidence: float = 0.0
    language: Optional[str] = None
    ok: bool = True
    error: Optional[str] = None
