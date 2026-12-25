"""The Nova API. ``uvicorn api.main:app`` migrates the database, builds the app and starts the jobs."""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse
from starlette.middleware.trustedhost import TrustedHostMiddleware

from api.middleware.logging import RequestLog
from api.middleware.same_origin import SameOriginWrites
from api.routes import (
    admin,
    chat,
    continuity,
    goals,
    health,
    knowledge,
    longitudinal,
    memory,
    messages,
    onboarding,
    people,
    proactive,
    relationship,
    safety,
    sessions,
    sync,
    tools,
    voice,
    yours,
)
from api.state import build_app_state
from background.scheduler import start_scheduler
from config import load_config

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("nova.api")

_ROUTES = (health, chat, messages, continuity, goals, people, memory, knowledge, yours, longitudinal, proactive,
           relationship, tools, voice, safety, onboarding, sessions, sync, admin)


@asynccontextmanager
async def lifespan(app: FastAPI):
    nova = app.state.nova = build_app_state()
    scheduler = start_scheduler(nova)
    try:
        yield
    finally:
        if scheduler is not None:
            scheduler.shutdown()
        nova.post_turn.shutdown()          # land the last turn's notes before the engine closes
        nova.engine.dispose()


async def _unexpected(request: Request, exc: Exception) -> JSONResponse:
    """The details go to the log, never to the caller."""
    logger.error("%s %s failed", request.method, request.url.path, exc_info=exc)
    return JSONResponse({"detail": "something went wrong on Nova's side"}, status_code=500)


def create_app() -> FastAPI:
    api = load_config("local.yaml")["api"]
    app = FastAPI(title="Nova AI", version="2.0.0", lifespan=lifespan)
    app.add_exception_handler(Exception, _unexpected)
    app.add_middleware(SameOriginWrites, allowed=api["allowed_origins"])
    app.add_middleware(TrustedHostMiddleware, allowed_hosts=api["allowed_hosts"])
    app.add_middleware(RequestLog)
    for module in _ROUTES:
        app.include_router(module.router)
    return app


app = create_app()
