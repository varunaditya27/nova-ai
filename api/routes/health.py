"""Is Nova up (``/health``), and could she answer right now (``/health/ready``)?"""
from __future__ import annotations

import logging

from fastapi import APIRouter, Depends, Response

from api.dependencies import get_state
from api.schemas import ReadyOut

logger = logging.getLogger("nova.api")
router = APIRouter(tags=["health"])


@router.get("/health")
def health() -> dict:
    return {"status": "ok"}


@router.get("/health/ready", response_model=ReadyOut)
def ready(response: Response, state=Depends(get_state)) -> ReadyOut:
    """What is missing is named, never why in detail: an error text can hold addresses and passwords."""
    try:
        with state.engine.connect() as conn:
            conn.exec_driver_sql("SELECT 1")
    except Exception:
        logger.exception("the database is unreachable")
        response.status_code = 503
        return ReadyOut(status="not_ready", missing="database")
    for client in (state.llm_clients["system2"], state.llm_clients["embed"]):
        trouble = client.trouble()
        if trouble:
            response.status_code = 503
            return ReadyOut(status="not_ready", missing="ollama" if trouble == "unreachable" else "model",
                            model=client.model)
    return ReadyOut(status="ready")
