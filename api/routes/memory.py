"""Memories: read them, find them, put them right, keep them, let them go."""
from __future__ import annotations

from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException

from api.dependencies import get_state
from api.forgetting import forget_memory, receipt_key
from api.indexing import index_episode
from api.schemas import (
    EarlierOut,
    ForgottenOut,
    IntegrityOut,
    MemoryAuditOut,
    MemoryCorrectionIn,
    MemoryOut,
    ReceiptIn,
    ReceiptOut,
    SemanticOut,
)
from backend.layer2_memory import cosine_similarity
from backend.layer12_privacy import apply_correction
from backend.layer12_privacy.correction_interface import CorrectionError
from backend.layer12_privacy.receipts import verify
from background import integrity_check_job
from infra.db.privacy_audit import PostgresPrivacyAudit

router = APIRouter(prefix="/memory", tags=["memory"])

_CLOSE = 0.5


def memory_out(m) -> MemoryOut:
    return MemoryOut(memory_id=str(m.memory_id), summary=m.summary, importance=m.importance_score,
                     created_at=m.created_at.isoformat() if m.created_at else None, topic_tags=m.topic_tags,
                     kept_for_good=m.is_anchored, faded=m.is_archived,
                     forget_on=m.auto_expiry_date.isoformat() if m.auto_expiry_date else None)


def fact_out(f) -> SemanticOut:
    return SemanticOut(memory_id=str(f.memory_id), statement=f.statement, confidence=f.confidence,
                       learned_at=f.created_at.isoformat() if f.created_at else None, times_confirmed=f.evidence_count,
                       earlier=[EarlierOut(statement=e.statement, until=e.until.isoformat()) for e in reversed(f.earlier)])


@router.get("/audit", response_model=MemoryAuditOut)
def everything_remembered(state=Depends(get_state)):
    uid = state.default_user_id
    memories = sorted(state.memories.candidate_memories(uid), reverse=True,
                      key=lambda m: m.created_at.isoformat() if m.created_at else "")
    return MemoryAuditOut(episodic=[memory_out(m) for m in memories],
                          semantic=[fact_out(f) for f in state.memories.active_semantic(uid)])


@router.get("/integrity", response_model=IntegrityOut)
def integrity(state=Depends(get_state)):
    """Have the tamper-evident logs been altered?"""
    return IntegrityOut(**integrity_check_job.run(state))


@router.get("/search", response_model=list[MemoryOut])
def search(q: str, limit: int = 5, state=Depends(get_state)):
    """By meaning ("the time I was scared"), falling back to the words when the model is unreachable."""
    memories = state.memories.candidate_memories(state.default_user_id)
    limit = max(1, min(limit, 25))
    try:
        wanted = state.embedder.embed(q)
    except Exception:
        return [memory_out(m) for m in memories if q.lower() in m.summary.lower()][:limit]
    scored = [(cosine_similarity(wanted, m.embedding), m) for m in memories]
    scored.sort(key=lambda pair: pair[0], reverse=True)
    return [memory_out(m) for score, m in scored[:limit] if score >= _CLOSE or q.lower() in m.summary.lower()]


@router.post("/receipt", response_model=ReceiptOut)
def check_receipt(body: ReceiptIn, state=Depends(get_state)):
    said = verify(receipt_key(state), body.receipt)
    return ReceiptOut(genuine=False) if said is None else \
        ReceiptOut(genuine=True, kind=said["kind"], places=said["places"], at=said["at"])


def _live(state, memory_id: str):
    memory = state.memories.get_episodic(memory_id)
    if memory is None or memory.is_deleted:
        raise HTTPException(status_code=404, detail="memory not found")
    return memory


@router.get("/{memory_id}", response_model=MemoryOut)
def one(memory_id: str, state=Depends(get_state)):
    return memory_out(_live(state, memory_id))


def _day(text: Optional[str]) -> Optional[date]:
    try:
        return date.fromisoformat(text) if text else None
    except ValueError:
        raise HTTPException(status_code=422, detail="the date must be YYYY-MM-DD")


@router.post("/{memory_id}/correct", response_model=MemoryOut)
def correct(memory_id: str, body: MemoryCorrectionIn, state=Depends(get_state)):
    memory = _live(state, memory_id)
    try:
        apply_correction(memory, body.correction_type,
                         embed_fn=state.embedder.embed, new_content=body.new_content,
                         expiry_date=_day(body.expiry_date))
    except CorrectionError as exc:
        raise HTTPException(status_code=422, detail=str(exc))
    state.memories.save_episodic(memory)
    index_episode(state, memory)
    PostgresPrivacyAudit(state.session_factory, state.default_user_id).append(
        "correct_memory", {"memory_id": memory_id, "correction_type": body.correction_type})
    return memory_out(memory)


@router.delete("/{memory_id}", response_model=ForgottenOut)
def forget(memory_id: str, and_messages: bool = True, state=Depends(get_state)):
    """Forget it: the memory, what was written from it and, unless told otherwise, the messages it
    came from. The receipt proves it without repeating it."""
    receipt = forget_memory(state, memory_id, and_messages=and_messages)
    if receipt is None:
        raise HTTPException(status_code=404, detail="memory not found")
    return ForgottenOut(receipt=receipt)
