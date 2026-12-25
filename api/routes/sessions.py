"""The sittings this conversation is made of, and Nova's note of each, which can be put right like anything she holds."""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException

from api.clock import iso
from api.dependencies import get_state
from api.schemas import SessionOut, SittingNoteIn

router = APIRouter(prefix="/sessions", tags=["sessions"])


def _out(sitting, first: str | None) -> SessionOut:
    return SessionOut(session_key=sitting.key, turn_count=sitting.turns, began_at=iso(sitting.began),
                      ended_at=iso(sitting.ended), note=sitting.note, first_message_id=first)


@router.get("", response_model=list[SessionOut])
def sessions(limit: int = 200, state=Depends(get_state)):
    """Newest first."""
    first = state.messages.first_of_each_sitting()
    return [_out(s, first.get(s.key)) for s in state.sittings.latest(max(1, min(limit, 1000)))]


@router.put("/{session_key}/note", response_model=SessionOut)
def put_note_right(session_key: str, body: SittingNoteIn, state=Depends(get_state)):
    sitting = state.sittings.get(session_key)
    if sitting is None:
        raise HTTPException(status_code=404, detail="no such sitting")
    state.sittings.write(session_key, body.note.strip(), sitting.noted_through)
    return _out(state.sittings.get(session_key), state.messages.first_of_each_sitting().get(session_key))
