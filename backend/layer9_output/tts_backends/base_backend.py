"""What the Voice Synthesizer needs from a text-to-speech provider (doc §5)."""

from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Optional

from backend.layer9_output.schemas import AudioResult


class TTSBackend(ABC):
    @abstractmethod
    def synthesize(self, ssml_text: str, voice_id: Optional[str] = None) -> AudioResult:
        """Render ``ssml_text`` to audio."""
