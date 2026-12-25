"""Runs what a turn leaves behind off the response path.

Reading a turn again to decide what to keep is a model call or two: seconds on a local machine.
A single worker does it in turn order, and the *next* turn waits for it (after the crisis scan, before
recall) so that what you just said is already known. The wait is capped: on a slow machine a reply that
misses the last note beats a reply that never comes. ``background=False`` runs inline (tests, scripts).
"""
from __future__ import annotations

import logging
from collections.abc import Callable
from concurrent.futures import Future, ThreadPoolExecutor
from concurrent.futures import TimeoutError as Timeout
from typing import Optional

logger = logging.getLogger("nova.api")

MAX_WAIT_S = 10.0


class PostTurnRunner:
    def __init__(self, reflect: Callable, background: bool) -> None:
        self._reflect = reflect
        self._executor = ThreadPoolExecutor(max_workers=1, thread_name_prefix="post-turn") \
            if background else None
        self._pending: Optional[Future] = None

    def submit(self, ctx) -> None:
        if self._executor is None:
            self._reflect(ctx)
        else:
            self._pending = self._executor.submit(self._reflect, ctx)

    def drain(self, timeout: Optional[float] = MAX_WAIT_S) -> None:
        """Wait for the previous turn's notes, up to ``timeout`` seconds (None: until done)."""
        if self._pending is None:
            return
        try:
            self._pending.result(timeout=timeout)
            self._pending = None
        except Timeout:
            logger.warning("last turn's notes are still being written; replying without them")
        except Exception:
            logger.exception("post-turn notes failed")
            self._pending = None

    def shutdown(self) -> None:
        self.drain(timeout=None)
        if self._executor is not None:
            self._executor.shutdown(wait=True)
