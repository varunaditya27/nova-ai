"""The optional HTTP backends: speech out (Kokoro) and speech in (faster-whisper).

Both degrade inside the backend: a connection error becomes a not-ok result, and the app falls back
to text."""
from __future__ import annotations

from types import SimpleNamespace

import httpx

from backend.layer9_output.stt_backends.whisper_backend import WhisperBackend
from backend.layer9_output.tts_backends.kokoro_backend import KokoroBackend

_TIMEOUT_S = 30.0


def _answer(r) -> SimpleNamespace:
    return SimpleNamespace(ok=r.is_success, status_code=r.status_code, content=r.content, json=r.json)


def build_voice_backend(config: dict) -> KokoroBackend:
    def request(method, url, payload=None):
        with httpx.Client(timeout=_TIMEOUT_S) as client:
            return _answer(client.request(method, url, json=payload))

    tts = config.get("tts") or {}
    return KokoroBackend(endpoint=tts.get("endpoint", "http://localhost:8880"),
                         default_voice=tts.get("default_voice", "af_sky"), request_fn=request)


def build_stt_backend(config: dict) -> WhisperBackend:
    def request(method, url, files=None, data=None):
        with httpx.Client(timeout=_TIMEOUT_S) as client:
            return _answer(client.request(method, url, files=files, data=data))

    stt = config.get("stt") or {}
    return WhisperBackend(endpoint=stt.get("endpoint", "http://localhost:8881"),
                          model=stt.get("model", "Systran/faster-whisper-small"), request_fn=request)
