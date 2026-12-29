"""The running app on a pretend calendar: real routes, real scheduler, real model.

Most jobs read the clock themselves, so every module of the app is handed one that says what day the story is on."""
from __future__ import annotations

import sys
from datetime import UTC, datetime, timedelta
from zoneinfo import ZoneInfo

from fastapi.testclient import TestClient

from api import main
from background.jobs import JOBS
from background.scheduler import run_due
from evals.nova import fresh
from infra.llm.ollama_client import OllamaClient

_NOW = [datetime(2026, 1, 5, tzinfo=UTC)]


class _Meta(type):
    def __instancecheck__(cls, other) -> bool:
        return isinstance(other, datetime)


class _Clock(datetime, metaclass=_Meta):
    @classmethod
    def now(cls, tz=None):
        return _NOW[0].astimezone(tz) if tz else _NOW[0].replace(tzinfo=None)


class Sim:
    def __init__(self, zone: str = "Asia/Kolkata") -> None:
        self.zone = ZoneInfo(zone)
        _NOW[0] = datetime(2026, 1, 5, tzinfo=UTC)
        self.app = fresh()
        self.app.config["scheduler"]["enabled"] = False
        self.app.clock.zone = self.zone
        self.brief = ""                       # everything the last reply was told
        self._spy()
        build, main.build_app_state = main.build_app_state, lambda: self.app
        self.http = TestClient(main.create_app(), raise_server_exceptions=False)
        self.http.__enter__()
        main.build_app_state = build
        for name, module in list(sys.modules.items()):
            if name.split(".")[0] in ("api", "background", "backend", "infra") and getattr(module, "datetime", None) is datetime:
                module.datetime = _Clock

    def _spy(self) -> None:
        complete = OllamaClient.complete

        def spy(client, prompt, **kw):
            if not kw.get("json_mode") and "Note to Nova" in prompt:
                self.brief = (kw.get("system") or "") + prompt
            return complete(client, prompt, **kw)

        OllamaClient.complete = spy

    def at(self, day: int, clock: str) -> None:
        """Move to ``day`` of the story, running whatever the scheduler would have on the way."""
        hour, minute = map(int, clock.split(":"))
        start = datetime(2026, 1, 5, hour, minute, tzinfo=self.zone)
        target = (start + timedelta(days=day)).astimezone(UTC)
        step = _NOW[0].astimezone(self.zone).replace(hour=10, minute=0)
        while (step := step + timedelta(hours=9 if step.hour == 10 else 15)).astimezone(UTC) < target:
            if step.astimezone(UTC) > _NOW[0]:
                self.tick(step.astimezone(UTC))
        self.tick(target)

    def tick(self, moment: datetime) -> None:
        _NOW[0] = moment
        run_due(self.app, JOBS)

    def now(self) -> datetime:
        return _NOW[0]

    def say(self, message: str, **typed) -> dict:
        """``typed``: what the web page sends beside a message, such as how long the draft got."""
        _NOW[0] += timedelta(minutes=2)
        got = self.http.post("/chat", json={"message": message, **typed})
        reply = got.json() if got.status_code == 200 else {"response": f"HTTP {got.status_code}", "conversation_mode": "",
                                                           "crisis_active": False, "tool_invoked": False}
        print(f"  you   {message}\n  nova  {reply['response']}   [{reply['conversation_mode']}]", flush=True)
        return reply

    def rows(self) -> list[dict]:
        """The conversation, oldest first."""
        return list(reversed(self.app.messages.history(limit=200)))

    def unprompted(self) -> list[dict]:
        return [r for r in self.rows() if r["proactive_item_id"]]
