"""Kokoro TTS backend (architecture doc §5.7).

Integrates with the Kokoro TTS service (Docker, ``localhost:8880``) via its OpenAI-compatible
``/v1/audio/speech`` endpoint. The HTTP transport is injected (``request_fn``) so the backend
is fully testable offline and degrades gracefully — any transport error yields a non-ok
``AudioResult`` rather than raising, so SC-3 can fall back to text.
"""

from __future__ import annotations

from collections.abc import Callable
from typing import Optional

from backend.layer9_output.schemas import AudioResult
from backend.layer9_output.tts_backends.base_backend import TTSBackend


class KokoroBackend(TTSBackend):
    def __init__(
        self,
        endpoint: str = "http://localhost:8880",
        default_voice: str = "af_sky",
        model: str = "kokoro",
        request_fn: Optional[Callable] = None,
    ) -> None:
        self.endpoint = endpoint.rstrip("/")
        self.default_voice = default_voice
        self.model = model
        self._request_fn = request_fn

    def synthesize(self, ssml_text: str, voice_id: Optional[str] = None) -> AudioResult:
        if self._request_fn is None:
            return AudioResult(ok=False, error="no TTS transport configured")
        payload = {
            "model": self.model,
            "input": ssml_text,
            "voice": voice_id or self.default_voice,
            "response_format": "mp3",
            # Kokoro-FastAPI reads markup aloud unless both switches are on (verified against the running image).
            "ssml": True,
            "allow_voice_tags": True,
        }
        try:
            resp = self._request_fn("POST", f"{self.endpoint}/v1/audio/speech", payload)
        except Exception as exc:  # transport/connection error → graceful fallback
            return AudioResult(ok=False, error=f"kokoro request failed: {exc}")
        if not getattr(resp, "ok", False):
            return AudioResult(ok=False, error=f"kokoro status {getattr(resp, 'status_code', '?')}")
        return AudioResult(audio_bytes=resp.content, content_type="audio/mpeg", ok=True)
