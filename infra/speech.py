"""The two optional speech services, both speaking OpenAI's API: Kokoro reads aloud, faster-whisper listens.

A failure raises ``httpx.HTTPError``; the routes answer 503 and the app stays with text."""
from __future__ import annotations

from typing import Optional

import httpx

_TIMEOUT = 30.0


class Speaker:
    def __init__(self, endpoint: str, default_voice: str, transport: Optional[httpx.BaseTransport] = None) -> None:
        self._url, self._voice, self._transport = f"{endpoint.rstrip('/')}/v1/audio/speech", default_voice, transport

    def say(self, ssml: str) -> bytes:
        with httpx.Client(timeout=_TIMEOUT, transport=self._transport) as client:
            # Kokoro-FastAPI reads markup aloud unless both switches are on (verified against the running image).
            answer = client.post(self._url, json={
                "model": "kokoro", "input": ssml, "voice": self._voice, "response_format": "mp3",
                "ssml": True, "allow_voice_tags": True})
        return answer.raise_for_status().content


class Listener:
    def __init__(self, endpoint: str, model: str, transport: Optional[httpx.BaseTransport] = None) -> None:
        self._url, self._model, self._transport = f"{endpoint.rstrip('/')}/v1/audio/transcriptions", model, transport

    def hear(self, audio: bytes, mime_type: str) -> str:
        with httpx.Client(timeout=_TIMEOUT, transport=self._transport) as client:
            answer = client.post(self._url, files={"file": ("audio", audio, mime_type)}, data={"model": self._model})
        return answer.raise_for_status().json()["text"]
