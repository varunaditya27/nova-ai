"""Layer 8: the reminders and notes Nova is holding, what she has done, and undoing it."""
from __future__ import annotations

from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException

from api.clock import iso
from api.dependencies import get_state
from api.schemas import ToolActionOut, ToolConfirmationOut, ToolRecordIn, ToolRecordOut, ToolResultOut
from backend.layer8_tools import Answer
from backend.layer8_tools.tools import KINDS

router = APIRouter(prefix="/tools", tags=["tools"])


def _result(answer: Answer) -> ToolResultOut:
    return ToolResultOut(ok=answer.action is not None,
                         result_summary=answer.action.result_summary if answer.action else "")


def _kind(name: str) -> str:
    if name not in KINDS:
        raise HTTPException(status_code=404, detail="Nova keeps reminders and notes")
    return KINDS[name]


@router.get("/records/{name}", response_model=list[ToolRecordOut])
def records(name: str, state=Depends(get_state)):
    return [ToolRecordOut(record_id=r.record_id, kind=r.kind, text=r.text, due_at=iso(r.due_at))
            for r in state.records.open(_kind(name))]


@router.post("/records/{name}", response_model=ToolResultOut, status_code=201)
def add(name: str, body: ToolRecordIn, state=Depends(get_state)):
    _kind(name)
    try:
        due = datetime.fromisoformat(body.due_at) if body.due_at else None
    except ValueError:
        raise HTTPException(status_code=422, detail="due_at must be an ISO date and time")
    if due is not None and due.tzinfo is None:
        due = due.replace(tzinfo=state.clock.zone)               # what the clock on their wall says
    answer = state.tools.request(name, "create", {"text": body.text.strip(), "due": due}, datetime.now(UTC))
    if answer.missing:
        raise HTTPException(status_code=422, detail=f"{answer.missing} is needed")
    return _result(answer)


@router.post("/records/{name}/{record_id}/{operation}", response_model=ToolResultOut)
def change(name: str, record_id: str, operation: str, state=Depends(get_state)):
    _kind(name)
    if operation not in ("complete", "delete"):
        raise HTTPException(status_code=404, detail="complete or delete")
    return _result(state.tools.request(name, operation, {"which": record_id}, datetime.now(UTC)))


@router.get("/pending", response_model=list[ToolConfirmationOut])
def pending(state=Depends(get_state)):
    return [ToolConfirmationOut(request_id=key, tool_name=w.tool, operation=w.operation)
            for key, w in state.tools.waiting(datetime.now(UTC)).items()]


@router.post("/confirm/{request_id}", response_model=ToolResultOut)
def confirm(request_id: str, state=Depends(get_state)):
    answer = state.tools.confirm(request_id, datetime.now(UTC))
    if answer is None:
        raise HTTPException(status_code=404, detail="nothing is waiting under that id")
    return _result(answer)


@router.post("/deny/{request_id}")
def deny(request_id: str, state=Depends(get_state)):
    if not state.tools.deny(request_id):
        raise HTTPException(status_code=404, detail="nothing is waiting under that id")
    return {"denied": request_id}


@router.post("/undo/{action_id}")
def undo(action_id: str, state=Depends(get_state)):
    return {"undone": state.tools.undo(action_id)}


@router.get("/history", response_model=list[ToolActionOut])
def history(state=Depends(get_state)):
    """Latest first."""
    return [ToolActionOut(action_id=a.action_id, tool_name=a.tool_name, operation=a.operation, undone=a.undone,
                          result_summary=a.result_summary, done_at=iso(a.timestamp)) for a in state.tools.actions.latest()]
