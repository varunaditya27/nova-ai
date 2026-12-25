"""Whether Nova and the user are still getting to know each other."""
from __future__ import annotations

from fastapi import APIRouter, Depends

from api.dependencies import get_state
from api.schemas import OnboardingOut

router = APIRouter(prefix="/onboarding", tags=["onboarding"])


@router.get("", response_model=OnboardingOut)
def onboarding_status(state=Depends(get_state)):
    now = state.onboarding.state()
    return OnboardingOut(cold_start_active=now["cold_start_active"], session_index=now["session_index"])
