"""How well Nova and the user know each other, and how they like to be talked to."""
from __future__ import annotations

from fastapi import APIRouter, Depends

from api.dependencies import get_state
from api.schemas import RelationshipOut

router = APIRouter(prefix="/relationship", tags=["relationship"])


@router.get("", response_model=RelationshipOut)
def relationship(state=Depends(get_state)):
    return RelationshipOut.model_validate(state.relationship.load(), from_attributes=True)
