"""Base STT backend interface, sibling to tts_backends/base_backend.py.

Abstract base for all speech-to-text providers so engine selection is transparent to callers.
"""

from __future__ import annotations

from abc import ABC, abstractmethod

from backend.layer9_output.schemas import TranscriptResult


class STTBackend(ABC):
    """Uniform interface the dictation endpoint calls every STT provider through."""

    @abstractmethod
    def transcribe(self, audio_bytes: bytes, mime_type: str = "audio/webm") -> TranscriptResult:
        """Transcribe ``audio_bytes`` to text, returning a TranscriptResult (ok flag + text/error)."""
