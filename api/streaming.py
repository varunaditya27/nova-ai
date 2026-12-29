"""SSE delivery of a finished turn, paced by Layer 9's typing overlay.

This is *paced delivery of the finished, checked reply*, not raw model tokens: the guardrails run on the
whole text before any of it is shown. Protocol: ``: waiting`` comments while Nova thinks (they keep every
proxy between here and the browser from giving up), then ``meta``, one ``token`` per word (concatenating
them reconstructs the reply exactly), and ``done``. A turn that failed is a single ``error``; nothing about it was stored."""
from __future__ import annotations

import json
import logging
import random
import re
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from concurrent.futures import TimeoutError as Timeout

from api.turns import Reply, take_turn
from backend.layer9_output import word_delays

logger = logging.getLogger("nova.api")

_HEARTBEAT_S = 10.0


def _sse(event: str, data: dict) -> str:
    return f"event: {event}\ndata: {json.dumps(data)}\n\n"


def _words(text: str) -> list[str]:
    """Each word with the whitespace after it; joined, they are the text again."""
    return re.findall(r"\S+\s*|\s+", text)


def _frames(reply: Reply, band: str, rng) -> Iterator[str]:
    facts = {"session_id": reply.session_id, "message_id": reply.message_id, "conversation_mode": reply.mode,
             "crisis_active": reply.crisis_active}
    yield _sse("meta", facts)
    words = _words(reply.text)
    for word, delay in zip(words, word_delays(words, reply.mode, band, rng)):
        yield _sse("token", {"token": word, "delay_ms": delay})
    yield _sse("done", {**facts, "tool_invoked": reply.tool_invoked, "echoes": reply.echoes})


def stream_reply(app, req, rng=random) -> Iterator[str]:
    """The turn runs to the end even if the browser goes away; its retry then finds the answer."""
    worker = ThreadPoolExecutor(max_workers=1, thread_name_prefix="turn")
    turn = worker.submit(take_turn, app, req)
    worker.shutdown(wait=False)
    while True:
        try:
            reply = turn.result(timeout=_HEARTBEAT_S)
            break
        except Timeout:
            if turn.done():                      # the turn itself timed out, not our waiting for it
                yield _sse("error", {"message": "Nova could not answer just now"})
                return
            yield ": waiting\n\n"
        except Exception:
            logger.exception("streamed turn failed")
            yield _sse("error", {"message": "Nova could not answer just now"})
            return
    yield from _frames(reply, app.clock.band(), rng)
