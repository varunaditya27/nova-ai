"""When Nova wrote first. Her message is part of the conversation (``GET /messages`` has it); these
routes tell an open app that there is one."""
from __future__ import annotations

import asyncio
import json
from collections.abc import AsyncIterator

from fastapi import APIRouter, Depends, Request
from fastapi.responses import StreamingResponse
from starlette.concurrency import run_in_threadpool

from api.clock import iso
from api.dependencies import get_state
from api.outreach import waiting
from api.schemas import ProactiveItemOut

router = APIRouter(prefix="/proactive", tags=["proactive"])

_POLL_S = 5.0
_HEARTBEATS = 3                      # polls between keep-alive comments


def _out(row: dict, kind: str) -> ProactiveItemOut:
    return ProactiveItemOut(item_id=row["proactive_item_id"], item_type=kind, status="sent", message=row["content"],
                            message_id=row["message_id"], sent_at=iso(row["created_at"]))


@router.get("", response_model=list[ProactiveItemOut])
def unanswered(state=Depends(get_state)):
    """What she said first and has not heard back about: at most one."""
    found = waiting(state)
    return [] if found is None else [_out(found[1], found[0].item_type if found[0] else "reminder")]


async def _watch(request: Request, state) -> AsyncIterator[str]:
    latest = await run_in_threadpool(state.messages.history, 1)
    cursor, beats = (latest[0]["row_id"] if latest else 0), 0
    yield ": listening\n\n"
    while not await request.is_disconnected():
        for row in await run_in_threadpool(state.messages.outreach_after, cursor):
            cursor = row["row_id"]
            yield f"event: message\ndata: {json.dumps(_out(row, 'outreach').model_dump())}\n\n"
        beats = (beats + 1) % _HEARTBEATS
        if beats == 0:
            yield ": listening\n\n"
        await asyncio.sleep(_POLL_S)


@router.get("/stream")
async def stream(request: Request, state=Depends(get_state)) -> StreamingResponse:
    return StreamingResponse(_watch(request, state), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"})
