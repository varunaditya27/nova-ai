"""Only this app's own pages may change anything.

Nova has no login: whoever reaches the port is the user. A web page open in the same browser can reach
it too, and a plain cross-site POST needs no permission from CORS. Browsers always say where such a
request came from, so anything that writes and comes from somewhere else is refused. (Rebinding a
hostname to 127.0.0.1 is stopped separately, by the allowed-hosts check.)"""
from __future__ import annotations

from starlette.responses import JSONResponse

_READS = {"GET", "HEAD", "OPTIONS"}


class SameOriginWrites:
    def __init__(self, app, allowed: list[str]) -> None:
        self.app = app
        self.allowed = set(allowed)

    async def __call__(self, scope, receive, send) -> None:
        if scope["type"] == "http" and scope["method"] not in _READS:
            headers = dict(scope["headers"])
            origin = headers.get(b"origin", b"").decode()
            elsewhere = headers.get(b"sec-fetch-site") == b"cross-site"
            if (origin and origin not in self.allowed) or (elsewhere and not origin):
                await JSONResponse({"detail": "this request came from another site"}, status_code=403)(
                    scope, receive, send)
                return
        await self.app(scope, receive, send)
