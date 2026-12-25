"""The speech services, as the routes meet them: what is sent, and what happens when nobody answers."""
import json

import httpx
import pytest
from fastapi.testclient import TestClient

from infra.speech import Listener, Speaker


def service(answer, seen=None):
    def handle(request):
        if seen is not None:
            seen.append(request)
        return answer
    return httpx.MockTransport(handle)


def nobody(request):
    raise httpx.ConnectError("refused", request=request)


def test_a_reply_is_sent_as_ssml_with_both_switches_on():
    seen = []
    assert Speaker("http://k/", "af_sky", service(httpx.Response(200, content=b"MP3"), seen)).say("<speak>hi</speak>") == b"MP3"
    sent = json.loads(seen[0].content)
    assert str(seen[0].url) == "http://k/v1/audio/speech" and sent["voice"] == "af_sky"
    assert sent["ssml"] is True and sent["allow_voice_tags"] is True


def test_a_recording_comes_back_as_words():
    seen = []
    heard = Listener("http://w", "small", service(httpx.Response(200, json={"text": "hello nova"}), seen)).hear(b"AUDIO", "audio/webm")
    assert heard == "hello nova" and b"AUDIO" in seen[0].read() and b"small" in seen[0].read()


@pytest.mark.parametrize("transport", [httpx.MockTransport(nobody), service(httpx.Response(500))])
def test_no_speech_service_is_a_503_not_a_crash(nova, client: TestClient, transport):
    nova.speaker, nova.listener = Speaker("http://k", "af_sky", transport), Listener("http://w", "small", transport)
    assert client.post("/voice", json={"text": "hi"}).status_code == 503
    assert client.post("/voice/transcribe", files={"file": ("a.webm", b"x", "audio/webm")}).status_code == 503
