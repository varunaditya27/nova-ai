"""Request log: method, path, status, duration. Never bodies or query strings, which hold private words."""
from __future__ import annotations

import logging
import time

logger = logging.getLogger("nova.api")


class RequestLog:
    def __init__(self, app) -> None:
        self.app = app

    async def __call__(self, scope, receive, send) -> None:
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return
        start = time.perf_counter()

        async def sending(message) -> None:
            if message["type"] == "http.response.start":
                logger.info("%s %s -> %s (%.0fms)", scope["method"], scope["path"], message["status"],
                            (time.perf_counter() - start) * 1000)
            await send(message)

        await self.app(scope, receive, sending)
