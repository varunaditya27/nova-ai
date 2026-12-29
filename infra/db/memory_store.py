"""Postgres-backed Layer-2 memory store — a drop-in for InMemoryMemoryStore.

Rich Layer-2 memory dataclasses are round-tripped through a JSONB ``payload`` column via
``memory_serde``; a few promoted, indexed columns carry the fields the read path filters on.
Every method opens a short-lived ``session_scope``; ORM rows never escape the store (callers
only ever see reconstructed dataclasses).
"""
from __future__ import annotations

from datetime import datetime
from typing import Optional
from uuid import UUID

import infra.db.models as m
from backend.layer2_memory.schemas import (
    EpisodicMemory,
    IdentityMemory,
    SemanticMemory,
    UserWorldModel,
)
from infra.db.engine import session_scope
from infra.db.memory_serde import from_jsonable, to_jsonable


class PostgresMemoryStore:
    def __init__(self, session_factory) -> None:
        self._sf = session_factory

    # ── Episodic ─────────────────────────────────────────────────────────
    def save_episodic(self, memory: EpisodicMemory) -> UUID:
        """Upsert. A forgotten memory stays forgotten: a background job that loaded the episode
        before the user deleted it must not write it back."""
        with session_scope(self._sf) as s:
            row = s.query(m.EpisodicMemory).filter_by(memory_id=str(memory.memory_id)).one_or_none()
            if row is None:
                s.add(m.EpisodicMemory(
                    user_id=str(memory.user_id), memory_id=str(memory.memory_id),
                    is_deleted=memory.is_deleted, is_archived=memory.is_archived,
                    payload=to_jsonable(memory),
                    **({"created_at": memory.created_at} if memory.created_at else {})))
            elif row.is_deleted and not memory.is_deleted:
                return memory.memory_id
            else:
                row.user_id = str(memory.user_id)
                row.is_deleted = memory.is_deleted
                row.is_archived = memory.is_archived
                row.payload = to_jsonable(memory)
        return memory.memory_id

    def get_episodic(self, memory_id: UUID) -> Optional[EpisodicMemory]:
        with session_scope(self._sf) as s:
            row = s.query(m.EpisodicMemory).filter_by(memory_id=str(memory_id)).one_or_none()
            return from_jsonable(EpisodicMemory, row.payload) if row else None

    def active_episodic(self, user_id) -> list[EpisodicMemory]:
        with session_scope(self._sf) as s:
            rows = (s.query(m.EpisodicMemory)
                    .filter_by(user_id=str(user_id), is_deleted=False, is_archived=False).all())
            return [from_jsonable(EpisodicMemory, r.payload) for r in rows]

    def recent_episodic(self, user_id, since: datetime) -> list[EpisodicMemory]:
        """Episodes since ``since``, oldest first and without their embeddings: for the readers that
        look at mood and topics over a window, which need neither the rest nor the vectors."""
        with session_scope(self._sf) as s:
            rows = (s.query(m.EpisodicMemory)
                    .filter_by(user_id=str(user_id), is_deleted=False)
                    .filter(m.EpisodicMemory.created_at >= since)
                    .order_by(m.EpisodicMemory.created_at).all())
            return [from_jsonable(EpisodicMemory, {**r.payload, "embedding": []}) for r in rows]

    def delete_episodic(self, memory_id) -> bool:
        """Logical delete (Layer-12 'forget'): flag is_deleted and zero the recall signal so the
        memory can never surface again, while the row + audit certificate remain for proof."""
        with session_scope(self._sf) as s:
            row = s.query(m.EpisodicMemory).filter_by(memory_id=str(memory_id)).one_or_none()
            if row is None:
                return False
            payload = {**(row.payload or {}), "embedding": [], "summary": "", "topic_tags": [],
                       "is_deleted": True}
            row.payload = payload
            row.is_deleted = True
            return True

    # ── Semantic ─────────────────────────────────────────────────────────
    def save_semantic(self, memory: SemanticMemory) -> UUID:
        with session_scope(self._sf) as s:
            row = s.query(m.SemanticMemory).filter_by(memory_id=str(memory.memory_id)).one_or_none()
            if row is None:
                s.add(m.SemanticMemory(
                    user_id=str(memory.user_id), memory_id=str(memory.memory_id),
                    is_deprecated=memory.is_deprecated, payload=to_jsonable(memory)))
            else:
                row.user_id = str(memory.user_id)
                row.is_deprecated = memory.is_deprecated
                row.payload = to_jsonable(memory)
        return memory.memory_id

    def active_semantic(self, user_id) -> list[SemanticMemory]:
        with session_scope(self._sf) as s:
            rows = (s.query(m.SemanticMemory)
                    .filter_by(user_id=str(user_id), is_deprecated=False).all())
            return [from_jsonable(SemanticMemory, r.payload) for r in rows]

    def ended_semantic(self, user_id) -> list[SemanticMemory]:
        """What used to be so and no longer is, wording and all. Not what was forgotten."""
        with session_scope(self._sf) as s:
            rows = s.query(m.SemanticMemory).filter_by(user_id=str(user_id), is_deprecated=True).all()
            facts = [from_jsonable(SemanticMemory, r.payload) for r in rows]
        return [f for f in facts if f.ended_at and f.statement]

    def get_semantic(self, memory_id) -> Optional[SemanticMemory]:
        with session_scope(self._sf) as s:
            row = s.query(m.SemanticMemory).filter_by(memory_id=str(memory_id)).one_or_none()
            return from_jsonable(SemanticMemory, row.payload) if row else None

    def forget_semantic(self, memory_id) -> None:
        """Forget a fact: no wording, no embedding, never active again."""
        fact = self.get_semantic(memory_id)
        if fact is not None:
            fact.statement, fact.embedding, fact.is_deprecated = "", [], True
            fact.earlier, fact.ended_at, fact.source_message_ids = [], None, []
            self.save_semantic(fact)

    # ── Identity (cross-user) ────────────────────────────────────────────
    def save_identity(self, belief: IdentityMemory) -> UUID:
        with session_scope(self._sf) as s:
            row = s.query(m.IdentityMemory).filter_by(belief_id=str(belief.belief_id)).one_or_none()
            if row is None:
                s.add(m.IdentityMemory(
                    belief_id=str(belief.belief_id), is_immutable=belief.is_immutable,
                    payload=to_jsonable(belief)))
            else:
                row.is_immutable = belief.is_immutable
                row.payload = to_jsonable(belief)
        return belief.belief_id

    def identity_beliefs(self) -> list[IdentityMemory]:
        with session_scope(self._sf) as s:
            rows = s.query(m.IdentityMemory).all()
            return [from_jsonable(IdentityMemory, r.payload) for r in rows]

    # ── Recall candidates ────────────────────────────────────────────────
    def candidate_memories(self, user_id) -> list[EpisodicMemory]:
        """Everything not forgotten, faded episodes included: the arbiter lets those through only on
        a strong cue. Facts are not recalled, they are simply known (``facts_for``)."""
        with session_scope(self._sf) as s:
            rows = s.query(m.EpisodicMemory).filter_by(user_id=str(user_id), is_deleted=False).all()
            return [from_jsonable(EpisodicMemory, r.payload) for r in rows]

    # ── User World Model ─────────────────────────────────────────────────
    def save_uwm(self, uwm: UserWorldModel) -> None:
        with session_scope(self._sf) as s:
            row = s.query(m.UserWorldModel).filter_by(user_id=str(uwm.user_id)).one_or_none()
            if row is None:
                s.add(m.UserWorldModel(user_id=str(uwm.user_id), payload=to_jsonable(uwm)))
            else:
                row.payload = to_jsonable(uwm)

    def load_uwm(self, user_id) -> Optional[UserWorldModel]:
        with session_scope(self._sf) as s:
            row = s.query(m.UserWorldModel).filter_by(user_id=str(user_id)).one_or_none()
            return from_jsonable(UserWorldModel, row.payload) if row else None
