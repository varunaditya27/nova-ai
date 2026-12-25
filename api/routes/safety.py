"""Recent times the safety layer stepped in or watched more closely."""
from __future__ import annotations

from fastapi import APIRouter, Depends

from api.dependencies import get_state
from api.schemas import SafetyEventOut

router = APIRouter(prefix="/safety", tags=["safety"])


@router.get("/events", response_model=list[SafetyEventOut])
def recent_events(limit: int = 20, state=Depends(get_state)):
    return [SafetyEventOut(tier=s.tier, confidence=s.confidence, signal_types=s.signal_types,
                           detected_at=s.detected_at.isoformat() if s.detected_at else None)
            for s in state.safety.recent(state.default_user_id, limit)]
