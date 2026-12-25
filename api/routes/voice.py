"""Voice, both ways: a reply read aloud (Kokoro) and speech typed out (faster-whisper). Both are
optional services; a 503 tells the client to stay with text."""
from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import Response

from api.dependencies import get_state
from api.schemas import TranscribeOut, VoiceRequest
from backend.layer9_output import synthesize

logger = logging.getLogger("nova.api")
router = APIRouter(tags=["voice"])

MAX_AUDIO_BYTES = 25 * 1024 * 1024


@router.post("/voice")
def synthesize_voice(req: VoiceRequest, state=Depends(get_state)) -> Response:
    if not req.text.strip():
        raise HTTPException(status_code=422, detail="text must not be empty")
    result = synthesize(req.text, state.voice_backend, req.conversation_mode, voice_id=req.voice_id)
    if not result.ok:
        logger.warning("voice synthesis failed: %s", result.error)
        raise HTTPException(status_code=503, detail="voice is unavailable")
    return Response(content=result.audio_bytes, media_type=result.content_type)


@router.post("/voice/transcribe", response_model=TranscribeOut)
def transcribe_voice(file: UploadFile = File(...), state=Depends(get_state)):
    audio = file.file.read(MAX_AUDIO_BYTES + 1)
    if len(audio) > MAX_AUDIO_BYTES:
        raise HTTPException(status_code=413, detail="that recording is too long")
    result = state.stt_backend.transcribe(audio, file.content_type or "audio/webm")
    if not result.ok:
        logger.warning("transcription failed: %s", result.error)
        raise HTTPException(status_code=503, detail="speech-to-text is unavailable")
    return TranscribeOut(transcript=result.transcript, confidence=result.confidence, language=result.language)
