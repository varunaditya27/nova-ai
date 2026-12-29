"""Their data, as a whole: take it away, bring it back, or have none of it exist."""
from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, Form, HTTPException, UploadFile
from fastapi.responses import Response

from api.dependencies import get_state
from api.indexing import rebuild, unindex
from api.schemas import ImportOut, PassphraseIn, SettingsIn, SettingsOut, WipeIn
from backend.layer2_memory import default_identity_beliefs
from infra.db.archive import NotEmpty, export_all, restore_all, wipe_all
from infra.locked_copy import WrongPassphrase, is_locked, lock, unlock

router = APIRouter(tags=["yours"])

WIPE_PHRASE = "forget everything"


def _file(state, archive: dict) -> Response:
    name = f"nova-{state.clock.today().isoformat()}.json"
    return Response(json.dumps(archive, ensure_ascii=False), media_type="application/json",
                    headers={"Content-Disposition": f'attachment; filename="{name}"'})


@router.get("/export")
def export(state=Depends(get_state)) -> Response:
    state.post_turn.drain(timeout=None)
    return _file(state, export_all(state.session_factory))


@router.post("/export")
def export_locked(body: PassphraseIn, state=Depends(get_state)) -> Response:
    """The same copy, readable only with the passphrase."""
    state.post_turn.drain(timeout=None)
    return _file(state, lock(export_all(state.session_factory), body.passphrase))


@router.post("/import", response_model=ImportOut)
def bring_back(file: UploadFile, passphrase: str = Form(""), state=Depends(get_state)):
    """Restore an export into an empty Nova. Refused when there is already a conversation here."""
    try:
        archive = json.load(file.file)
        restored = restore_all(state.session_factory, unlock(archive, passphrase) if is_locked(archive) else archive)
    except WrongPassphrase:
        raise HTTPException(status_code=423, detail="this copy is locked, and that passphrase does not open it")
    except NotEmpty:
        raise HTTPException(status_code=409, detail="there is already a conversation here; erase it first")
    except (ValueError, KeyError, AttributeError, TypeError):
        raise HTTPException(status_code=422, detail="this file is not a Nova export")
    rebuild(state)
    return ImportOut(restored=restored)


@router.post("/wipe", status_code=204)
def wipe(body: WipeIn, state=Depends(get_state)):
    """Everything, everywhere, for good. The phrase is the confirmation."""
    if body.confirm.strip().lower() != WIPE_PHRASE:
        raise HTTPException(status_code=422, detail=f'type "{WIPE_PHRASE}" to confirm')
    with state.turn_lock:
        state.post_turn.drain(timeout=None)   # inside the lock: a turn still running has not queued its notes yet
        unindex(state, [m.memory_id for m in state.memories.candidate_memories(state.default_user_id)])
        wipe_all(state.session_factory)
        for belief in default_identity_beliefs():        # she starts again as who she was at the start
            state.memories.save_identity(belief)


def _settings(state) -> SettingsOut:
    return SettingsOut(outreach_enabled=state.settings.get("outreach_enabled", True),
                       outreach_quiet_until=state.settings.get("outreach_quiet_until", None),
                       timezone=str(state.clock.zone))


@router.get("/settings", response_model=SettingsOut)
def read_settings(state=Depends(get_state)):
    return _settings(state)


@router.put("/settings", response_model=SettingsOut)
def change_settings(body: SettingsIn, state=Depends(get_state)):
    if body.outreach_enabled is not None:
        state.settings.set("outreach_enabled", body.outreach_enabled)
    if body.quiet_days is not None:
        until = datetime.now(UTC) + timedelta(days=max(0, min(body.quiet_days, 365)))
        state.settings.set("outreach_quiet_until", until.isoformat() if body.quiet_days > 0 else None)
    return _settings(state)
