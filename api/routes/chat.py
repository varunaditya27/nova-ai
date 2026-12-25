"""Chat — ``POST /chat`` returns the finished turn; ``POST /chat/stream`` paces it out as SSE.

Both are sync ``def``: FastAPI runs them in a worker thread, which is where a turn belongs."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import StreamingResponse

from api.dependencies import get_state
from api.schemas import ChatRequest, ChatResponse, EchoOut
from api.streaming import stream_reply
from api.turns import take_turn
from backend.pipeline import TurnFailed

router = APIRouter(tags=["chat"])


def _checked(req: ChatRequest) -> ChatRequest:
    if not req.message.strip():
        raise HTTPException(status_code=422, detail="message must not be empty")
    return req


@router.post("/chat", response_model=ChatResponse)
def chat(req: ChatRequest = Depends(_checked), state=Depends(get_state)) -> ChatResponse:
    try:
        reply = take_turn(state, req)
    except TurnFailed:
        raise HTTPException(status_code=503, detail="Nova could not answer just now; your message was not stored")
    return ChatResponse(
        response=reply.text, message_id=reply.message_id, conversation_mode=reply.mode,
        crisis_active=reply.crisis_active, crisis_tier=reply.crisis_tier, tool_invoked=reply.tool_invoked,
        echoes=[EchoOut(**e) for e in reply.echoes], session_id=reply.session_id)


@router.post("/chat/stream")
def chat_stream(req: ChatRequest = Depends(_checked), state=Depends(get_state)) -> StreamingResponse:
    return StreamingResponse(stream_reply(state, req), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})
