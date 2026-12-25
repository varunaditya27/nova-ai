"""The sittings this conversation is made of."""
from __future__ import annotations

from fastapi import APIRouter, Depends

from api.dependencies import get_state
from api.schemas import SessionOut
from infra.db.session_store import all_sessions

router = APIRouter(prefix="/sessions", tags=["sessions"])


@router.get("", response_model=list[SessionOut])
def sessions(state=Depends(get_state)):
    return [SessionOut(session_key=key, turn_count=turns)
            for key, turns in all_sessions(state.session_factory, state.default_user_id)]
