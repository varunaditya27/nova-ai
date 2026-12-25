"""Layer 8: the reminders and notes Nova is holding, what she has done, and undoing it."""
from __future__ import annotations

from datetime import UTC, datetime

from fastapi import APIRouter, Depends, HTTPException

from api.dependencies import get_state
from api.schemas import ToolActionOut, ToolConfirmationOut, ToolRecordIn, ToolRecordOut, ToolResultOut
from backend.layer8_tools import ToolOutcome

router = APIRouter(prefix="/tools", tags=["tools"])

_KINDS = {"reminders": "reminder", "notes": "note"}


def _result(result) -> ToolResultOut:
    return ToolResultOut(ok=result.outcome == ToolOutcome.SUCCESS.value, tool_name=result.tool_name,
                         operation=result.operation, outcome=result.outcome, result_summary=result.result_summary,
                         error_message=result.error_message)


def _kind(name: str) -> str:
    if name not in _KINDS:
        raise HTTPException(status_code=404, detail="Nova keeps reminders and notes")
    return _KINDS[name]


@router.get("/records/{name}", response_model=list[ToolRecordOut])
def records(name: str, state=Depends(get_state)):
    return [ToolRecordOut(record_id=r.record_id, kind=r.kind, text=r.text,
                          due_at=r.due_at.isoformat() if r.due_at else None) for r in state.records.open(_kind(name))]


@router.post("/records/{name}", response_model=ToolResultOut, status_code=201)
def add(name: str, body: ToolRecordIn, state=Depends(get_state)):
    _kind(name)
    try:
        due = datetime.fromisoformat(body.due_at) if body.due_at else None
    except ValueError:
        raise HTTPException(status_code=422, detail="due_at must be an ISO date and time")
    if due is not None and due.tzinfo is None:
        due = due.replace(tzinfo=state.clock.zone)               # what the clock on their wall says
    out = state.tool_manager.request(name, "create", {"text": body.text.strip(), "due": due,
                                                      "now": datetime.now(UTC)}, user_id=state.default_user_id)
    if out.missing_parameter:
        raise HTTPException(status_code=422, detail=f"{out.missing_parameter} is needed")
    return _result(out.result)


@router.post("/records/{name}/{record_id}/{operation}", response_model=ToolResultOut)
def change(name: str, record_id: str, operation: str, state=Depends(get_state)):
    _kind(name)
    if operation not in ("complete", "delete"):
        raise HTTPException(status_code=404, detail="complete or delete")
    out = state.tool_manager.request(name, operation, {"which": record_id}, user_id=state.default_user_id)
    return _result(out.result)


@router.get("/pending", response_model=list[ToolConfirmationOut])
def pending(state=Depends(get_state)):
    return [ToolConfirmationOut(request_id=key, tool_name=p.tool_name, action_type=p.action_type,
                                action_description=p.description, tier=p.tier, reversible=p.reversible)
            for key, p in state.tool_manager.pending(state.default_user_id).items()]


@router.post("/confirm/{request_id}", response_model=ToolResultOut)
def confirm(request_id: str, state=Depends(get_state)):
    out = state.tool_manager.confirm_action(request_id, state.default_user_id)
    if out.result is None:
        raise HTTPException(status_code=404, detail="nothing is waiting under that id")
    return _result(out.result)


@router.post("/deny/{request_id}")
def deny(request_id: str, state=Depends(get_state)):
    if not state.tool_manager.deny_action(request_id, state.default_user_id):
        raise HTTPException(status_code=404, detail="nothing is waiting under that id")
    return {"denied": request_id}


@router.post("/undo/{action_id}")
def undo(action_id: str, state=Depends(get_state)):
    return {"undone": state.tool_manager.undo_action(action_id, state.default_user_id)}


@router.get("/history", response_model=list[ToolActionOut])
def history(state=Depends(get_state)):
    return [ToolActionOut(action_id=r.action_id, tool_name=r.tool_name, operation=r.operation,
                          action_type=r.action_type, outcome=r.outcome, result_summary=r.result_summary or "",
                          undone=r.undone) for r in state.tool_manager.recorder.get_action_history()]
