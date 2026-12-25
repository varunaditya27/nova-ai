"""Voice, both ways: a reply read aloud (Kokoro) and speech typed out (faster-whisper). Both are
optional services; a 503 tells the client to stay with text."""
from __future__ import annotations

import logging

import httpx
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import Response

from api.dependencies import get_state
from api.schemas import TranscribeOut, VoiceRequest
from backend.layer9_output import generate_ssml

logger = logging.getLogger("nova.api")
router = APIRouter(tags=["voice"])

MAX_AUDIO_BYTES = 25 * 1024 * 1024


@router.post("/voice")
def synthesize_voice(req: VoiceRequest, state=Depends(get_state)) -> Response:
    if not req.text.strip():
        raise HTTPException(status_code=422, detail="text must not be empty")
    try:
        audio = state.speaker.say(generate_ssml(req.text, req.conversation_mode))
    except httpx.HTTPError as why:
        logger.warning("could not read a reply aloud: %s", why)
        raise HTTPException(status_code=503, detail="voice is unavailable")
    return Response(content=audio, media_type="audio/mpeg")


@router.post("/voice/transcribe", response_model=TranscribeOut)
def transcribe_voice(file: UploadFile = File(...), state=Depends(get_state)):
    audio = file.file.read(MAX_AUDIO_BYTES + 1)
    if len(audio) > MAX_AUDIO_BYTES:
        raise HTTPException(status_code=413, detail="that recording is too long")
    try:
        heard = state.listener.hear(audio, file.content_type or "audio/webm")
    except httpx.HTTPError as why:
        logger.warning("could not write down a recording: %s", why)
        raise HTTPException(status_code=503, detail="speech-to-text is unavailable")
    return TranscribeOut(transcript=heard)
